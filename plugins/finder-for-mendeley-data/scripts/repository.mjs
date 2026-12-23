// Source: scripts/finders/repository.mjs. Sync portable copies with scripts/sync_finders.py.
import {boundedJSON, makeTool, privateQuery, PublicError, serve, validate} from './runtime.mjs';
import {
  citeRecord, compareRecords, createRecordCache, draftChangesSchema,
  prepareDraft, readPair, refreshOption
} from './evidence.mjs';

// All repository responses are untrusted data.
export const clean = (value, n = 300) => (typeof value === "string" ? value : "")
  .slice(0, n * 8)
  .replace(/<(script|style)\b[^>]{0,512}>[\s\S]*?(?:<\/\1\s*>|$)/gi, " ")
  .replace(/<!--[\s\S]*?(?:-->|$)|<\/?[a-z][^<>]{0,1024}>/gi, " ")
  .replace(/&amp;/gi, "&").replace(/&quot;/gi, '"').replace(/&#39;/g, "'")
  .replace(/&lt;/gi, "<").replace(/&gt;/gi, ">").replace(/&nbsp;/gi, " ")
  .replace(/[\u0000-\u001f\u007f-\u009f\u2028-\u202e\u2066-\u2069]/g, " ")
  .replace(/\s+/g, " ").trim().slice(0, n).replace(/[\ud800-\udbff]$/, "");

// A malformed hit should not discard valid neighbors. Never present a failed
// verification as a successful empty search, or count omissions as results.
export function searchPage({rows, parse, total}, page, limit) {
  if (!Array.isArray(rows)) throw new Error("schema");
  const records = [], warnings = [];
  const sample = rows.slice(0, limit);
  for (const row of sample) {
    if (!row || typeof row !== "object" || Array.isArray(row)) continue;
    try {
      const result = parse(row);
      if (result?.title && result.id && result.url) records.push(result);
    } catch (error) {
      if (!["invalid", "schema", "unavailable"].includes(error.message)) throw error;
    }
  }
  const omittedCount = sample.length - records.length;
  if (omittedCount && !records.length) throw new Error("schema");
  if (omittedCount) warnings.push("Unverified results omitted from this page (" + omittedCount + ").");
  const reportedTotal = Number.isSafeInteger(total) && total >= 0 ? total : null;
  const hasMore = reportedTotal === null ? null : page * limit < reportedTotal;
  return {page, limit, count:records.length, records, omittedCount, warnings, reportedTotal, hasMore};
}

function createClient({origin, key, interval = 1100, timeout = 30000}) {
  let nextSlot = 0, pauseUntil = 0;
  function checkLimit() {
    if (Date.now() < pauseUntil) throw new Error('busy');
  }
  // Two requests may start together after an idle period. The sustained rate stays one per interval.
  const burst = 2, maxWait = 20000;
  async function requestJSON(url, {method = 'GET', body} = {}) {
    const u = new URL(url);
    const post = method === 'POST' && key === 'figshare' && u.pathname === '/v2/articles/search';
    if (u.origin !== origin || u.username || u.password || u.hash || (method !== 'GET' && !post))
      throw new Error('invalid');

    checkLimit();
    const now = Date.now(), slot = Math.max(now, nextSlot - (burst - 1) * interval);
    if (slot - now > maxWait) throw new Error('busy');
    nextSlot = Math.max(now, nextSlot) + interval;
    if (slot > now) await new Promise(resolve => setTimeout(resolve, slot - now));
    checkLimit();

    let response;
    try {
      response = await fetch(u.href, {
        method, redirect: 'manual', body: post ? body : undefined, signal: AbortSignal.timeout(timeout),
        headers: {
          Accept: 'application/json',
          'User-Agent': 'OpenScholarshipFinder/1.1 (+https://github.com/Johnetordoff/osf-open)',
          ...(post ? {'Content-Type': 'application/json'} : {})
        }
      });
    } catch {
      throw new Error('network');
    }
    const {status} = response;
    if (!response.ok) await response.body?.cancel().catch(() => {});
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
  const format = {type: 'string', enum: ['json', 'apa', 'bibtex', 'ris'], default: 'json'};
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
      'Get structured metadata, an APA-style draft, BibTeX or RIS. Check completeness warnings before importing.',
      {id, format, refresh}, ['id']),
    makeTool(key + '_compare', 'Compare two ' + name + ' records',
      'Compare reported metadata of two public records. Missing fields stay unknown; this does not compare file contents or establish a shared version family.',
      {first: id, second: id, refresh}, ['first', 'second']),
    makeTool(key + '_edit_draft', 'Edit a local ' + name + ' research draft',
      'Preview reversible edits to a citation or notes with APA-style, BibTeX and RIS drafts. The source DOI, access, license and original fields stay intact.',
      {id, changes: draftChangesSchema, refresh}, ['id', 'changes'])
  ];
}

function errorHandler({idHelp, name}) {
  const messages = {
    network: 'Could not connect to the repository. Check service availability and try later.',
    redirect: 'The repository redirected the lookup, often a sign of maintenance. No redirect was followed. Check the repository website and try later.',
    offline: 'The repository search is not available right now. This is not an empty result. Check the repository website and try later.',
    format: 'The repository did not return readable JSON. Try later.',
    busy: 'Repository requests are temporarily limited. Stop here and wait for the provider cooldown before another lookup.',
    privateQuery: 'Use public keywords without credentials, email addresses or URLs. Use the record tool for identifiers.',
    draft: 'Use public text in editable draft fields only. Remove credentials, signed links and email addresses. Keep the original DOI, access and license.',
    invalid: 'Use public keywords, a limit of 1–10 and page 1–25 for search; id for lookup; id and optional json, apa, bibtex or ris format for citation; first and second for comparison; id and allowed changes for a local draft preview. ' + idHelp,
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

export function repositoryOptions(provider) {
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
      if (privateQuery(query)) throw new Error('privateQuery');
      let response;
      try { response = await search(requestJSON, query, limit, page); }
      // A missing search service is an outage, not an unknown record identifier.
      catch (error) { throw error.message === 'unavailable' ? new Error('offline') : error; }
      return {repository: name, ...searchPage(response, page, limit)};
    }
    if (operation === 'compare') {
      const {first, second, lookup} = await readPair(args, normalize, readRecord);
      return {...compareRecords(first, second, name), lookup};
    }
    let draft;
    if (operation === 'edit_draft') {
      try { draft = prepareDraft(args.changes); }
      catch { throw new Error('draft'); }
    }
    const {value, lookup} = await readRecord(normalize(args.id), args.refresh);
    switch (operation) {
      case 'record': return {repository: name, record: value, lookup};
      case 'cite': return {...citeRecord(value, name, args.format), lookup};
      case 'edit_draft': return {...draft(value, name), lookup};
      default: throw new Error('invalid');
    }
  }

  return {
    serverInfo: {name: key.replaceAll('_', '-') + '-finder', title: 'Finder for ' + name, version: '1.1.1'},
    tools: repositoryTools(provider), invoke, errorMessage: errorHandler(provider)
  };
}

export const serveRepository = provider => serve(repositoryOptions(provider));
