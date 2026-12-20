// Source: scripts/finders/repository.mjs. Sync portable copies with scripts/sync_finders.py.
import {boundedJSON, makeTool, privateQuery, PublicError, serve, validate} from './runtime.mjs';
import {
  citeRecord, compareRecords, createRecordCache, draftChangesSchema,
  prepareDraft, readPair, refreshOption
} from './evidence.mjs';

// All repository responses are untrusted data.
export function clean(value, max = 300) {
  if (typeof value !== 'string') return '';
  return value.replace(/<[^>]{1,600}>/g, ' ')
    .replace(/&amp;/gi, '&').replace(/&quot;/gi, '"').replace(/&#39;/g, "'")
    .replace(/&lt;/gi, '<').replace(/&gt;/gi, '>')
    .replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, ' ')
    .replace(/\s+/g, ' ').trim().slice(0, max);
}

function createClient({origin, key, interval = 1100, timeout = 12000}) {
  let nextSlot = 0, pauseUntil = 0;
  function checkLimit() {
    if (Date.now() < pauseUntil) throw new Error('busy');
  }
  async function requestJSON(url, {method = 'GET', body} = {}) {
    const u = new URL(url);
    const post = method === 'POST' && key === 'figshare' && u.pathname === '/v2/articles/search';
    if (u.origin !== origin || u.username || u.password || u.hash || (method !== 'GET' && !post))
      throw new Error('invalid');

    checkLimit();
    const now = Date.now(), slot = Math.max(now, nextSlot);
    if (slot - now > 4800) throw new Error('busy');
    nextSlot = slot + interval;
    if (slot > now) await new Promise(resolve => setTimeout(resolve, slot - now));
    checkLimit();

    let response;
    try {
      response = await fetch(u.href, {
        method, redirect: 'manual', body: post ? body : undefined, signal: AbortSignal.timeout(timeout),
        headers: {
          Accept: 'application/json',
          'User-Agent': 'OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)',
          ...(post ? {'Content-Type': 'application/json'} : {})
        }
      });
    } catch {
      throw new Error('network');
    }
    const {status} = response;
    if (status >= 300 && status < 400) throw new Error('redirect');
    if (status === 429 || status === 503) {
      const retry = response.headers.get('Retry-After');
      const ms = /^\d+$/.test(retry) ? Number(retry) * 1000 : Date.parse(retry || '') - Date.now();
      pauseUntil = Date.now() + Math.max(60000, ms || 0);
      throw new Error('busy');
    }
    if ([401, 403, 404, 410].includes(status)) throw new Error('unavailable');
    if (!response.ok) throw new Error('http' + status);
    try {
      return await boundedJSON(response, 8000000);
    } catch (e) {
      throw new Error(e.message === 'too large' ? 'too large' : 'format');
    }
  }
  return {requestJSON, checkLimit};
}

function repositoryTools({key, name, idHelp, searchBy = 'by public keywords'}) {
  const id = {type: 'string', minLength: 1, maxLength: 320, description: idHelp};
  const format = {type: 'string', enum: ['json', 'apa'], default: 'json'};
  const refresh = refreshOption;
  return [
    makeTool(key + '_search', 'Search ' + name,
      'Find published ' + name + ' records ' + searchBy + '. Returns citation metadata and links. Keep the same limit for successive pages.', {
        query: {type: 'string', description: 'Public keywords only. Never send private text, secrets or URLs.', minLength: 1, maxLength: 160},
        limit: {type: 'integer', minimum: 1, maximum: 10, default: 5},
        page: {type: 'integer', minimum: 1, maximum: 25, default: 1}
      }, ['query']),
    makeTool(key + '_record', 'Read a ' + name + ' record',
      'Read one published record. ' + idHelp + ' Cite only returned metadata. No file downloads.',
      {id, refresh}, ['id']),
    makeTool(key + '_cite', 'Prepare a ' + name + ' citation',
      'Prepare a structured citation and metadata completeness warnings, or an APA-style draft. No files are read.',
      {id, format, refresh}, ['id']),
    makeTool(key + '_compare', 'Compare two ' + name + ' records',
      'Compare reported metadata of two public records. Missing fields stay unknown; this does not compare file contents or establish a shared version family.',
      {first: id, second: id, refresh}, ['first', 'second']),
    makeTool(key + '_edit_draft', 'Edit a local ' + name + ' research draft',
      'Preview reversible edits to a citation or notes without changing the repository. The source DOI, access, license and original fields stay intact.',
      {id, changes: draftChangesSchema, refresh}, ['id', 'changes'])
  ];
}

function errorHandler({idHelp, name}) {
  const messages = {
    network: 'Could not connect to the repository. Check service availability and try later.',
    redirect: 'The repository redirected the lookup. No redirect was followed.',
    format: 'The repository did not return readable JSON. Try later.',
    busy: 'Repository requests are temporarily limited. Stop here and wait for the provider cooldown before another lookup.',
    invalid: 'Use public keywords, a limit of 1–10 and page 1–25 for search; id for lookup; id and optional json/apa format for citation; first and second for comparison; id and allowed changes for a local draft preview. ' + idHelp,
    unavailable: 'A public record could not be confirmed. Check its identifier and publication status in ' + name + '.',
    schema: 'The repository response could not be verified. Check the original record before citing.',
    'too large': 'Record metadata exceeds the safe size limit. Open the record on the repository.'
  };
  return error => {
    const code = error instanceof PublicError ? 'invalid' : error.message;
    if (Object.hasOwn(messages, code)) return messages[code];
    if (/^http[45][0-9]{2}$/.test(code)) return 'Repository returned HTTP ' + code.slice(4) + '. Check the lookup before trying later.';
    return 'Unexpected metadata. No record was confirmed.';
  };
}

export function serveRepository(provider) {
  const {key, name, normalize, record, search} = provider;
  const {requestJSON, checkLimit} = createClient(provider);
  const cache = createRecordCache();
  const validation = {trimIds: true};
  function readRecord(id, refresh) {
    checkLimit(); // A cache hit must never bypass a provider cooldown.
    return cache.get(id.toLowerCase(), () => record(requestJSON, id), refresh);
  }

  async function invoke(tool, args) {
    validate(tool, args, validation);
    const operation = tool.name.slice(key.length + 1);
    if (operation === 'search') {
      const {limit = 5, page = 1} = args;
      const query = args.query.trim();
      if (privateQuery(query)) throw new Error('invalid');
      const records = await search(requestJSON, query, limit, page);
      return {repository: name, page, limit, count: records.length, records};
    }
    if (operation === 'compare') {
      const {first, second, lookup} = await readPair(args, normalize, readRecord);
      return {...compareRecords(first, second, name), lookup};
    }
    const draft = operation === 'edit_draft' ? prepareDraft(args.changes) : null;
    const {value, lookup} = await readRecord(normalize(args.id), args.refresh);
    switch (operation) {
      case 'record': return {repository: name, record: value, lookup};
      case 'cite': return {...citeRecord(value, name, args.format), lookup};
      case 'edit_draft': return {...draft(value, name), lookup};
      default: throw new Error('invalid');
    }
  }

  return serve({
    serverInfo: {name: key.replaceAll('_', '-') + '-finder', title: 'Finder for ' + name, version: '1.1.0'},
    tools: repositoryTools(provider), invoke, errorMessage: errorHandler(provider)
  });
}
