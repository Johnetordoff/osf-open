// UVA LibraData. One anonymous metadata request, no redirects or retries in read().
import {privateText, verifiedPage} from './indexes.mjs';
const origin = 'https://dataverse.lib.virginia.edu';
const published = '/api/datasets/:persistentId/versions/:latest-published';
const doi = /^10\.18130\/(?:[A-Za-z0-9][A-Za-z0-9._-]*\/)*[A-Za-z0-9][A-Za-z0-9._-]*$/;
const controls = /[\p{Cc}\p{Cf}]/u;
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const fail = code => { throw new Error(code); };

function text(value, size) {
  if (typeof value !== 'string' || value.length > 4096) fail('schema');
  const clean = value.replace(/<[^>]+>/g, ' ').replace(/[\p{Cc}\p{Cf}<>]/gu, ' ')
    .replace(/\s+/g, ' ').trim();
  if (!clean || privateText(clean)) fail('schema');
  return clean.slice(0, size).toWellFormed();
}

function identifier(value, input = false) {
  const error = input ? 'invalid' : 'schema';
  if (typeof value !== 'string' || value.length > 240 || controls.test(value)) fail(error);
  if (!input && !/^doi:/i.test(value)) fail(error);
  const id = value.replace(/^(?:doi:|https:\/\/doi\.org\/)/i, '');
  if (!doi.test(id)) fail(error);
  return id;
}

// Never emit a provider-supplied URL. Confirm its identity if present.
function citation(row, id, title, authors, date) {
  const url = 'https://doi.org/' + id;
  const native = origin + '/dataset.xhtml?persistentId=doi:' + id;
  for (const key of ['url', 'datasetPersistentURL', 'datasetPersistentUrl']) {
    if (!Object.hasOwn(row, key)) continue;
    const link = row[key];
    if (typeof link !== 'string' || link.length > 512) fail('schema');
    const decoded = link.replace(/%3a/ig, ':').replace(/%2f/ig, '/').toLowerCase();
    if (decoded !== url.toLowerCase() && decoded !== native.toLowerCase()) fail('schema');
  }
  if (!Array.isArray(authors)) fail('schema');
  const record = {id, title: text(title, 450), url, authors: authors.slice(0, 12).map(a => text(a, 160)), authorCount: authors.length};
  if (date != null) {
    if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}(?:T[0-9:.+-]+Z?)?$/.test(date)
      || date.length > 40 || !Number.isFinite(Date.parse(date))
      || !Number.isFinite(Date.parse(date.slice(0,10))) || new Date(date.slice(0,10)).toISOString().slice(0,10)!==date.slice(0,10)) fail('schema');
    record.date = date;
  }
  return record;
}

function release(data, requested) {
  if (data.versionState !== 'RELEASED') fail('unavailable');
  const id = identifier(data.datasetPersistentId);
  if (id.toLowerCase() !== requested.toLowerCase()) fail('schema');
  const {versionNumber: major, versionMinorNumber: minor} = data;
  if (!Number.isSafeInteger(major) || major < 1 || !Number.isSafeInteger(minor) || minor < 0) fail('schema');
  const fields = data.metadataBlocks?.citation?.fields;
  if (!Array.isArray(fields) || !fields.every(object)) fail('schema');
  const titles = fields.filter(f => f.typeName === 'title');
  const creators = fields.filter(f => f.typeName === 'author');
  if (titles.length !== 1 || creators.length > 1) fail('schema');
  const authors = creators.length ? creators[0].value : [];
  if (!Array.isArray(authors)) fail('schema');
  const names = authors.slice(0, 12).map(a => a?.authorName?.value);
  return {...citation(data, id, titles[0].value, names, data.releaseTime), authorCount: creators.length ? authors.length : null, version: major + '.' + minor};
}

function result(item) {
  if (!object(item) || item.type !== 'dataset') fail('schema');
  if (!item.published_at || ['versionState', 'version_state'].some(key =>
    Object.hasOwn(item, key) && item[key] !== 'RELEASED')) fail('unavailable');
  return {...citation(item, identifier(item.global_id), item.name, item.authors ?? [], item.published_at), authorCount: item.authors?.length ?? null};
}

export async function dataverse(source, args, read, page) {
  if (source !== 'uva' || !object(args)) fail('invalid');
  const {query, limit} = args;
  let request, requested;
  if (Object.hasOwn(args, 'id')) {
    if (Object.keys(args).length !== 1) fail('invalid');
    requested = identifier(args.id, true);
    request = published + '?' + new URLSearchParams({persistentId: 'doi:' + requested, excludeFiles: 'true'});
  } else {
    if (Object.keys(args).some(k => !['query', 'limit'].includes(k))
      || !Number.isInteger(limit) || limit < 1 || limit > 3
      || typeof query !== 'string' || query.length > 120 || !/[\p{L}\p{N}]/u.test(query)
      || controls.test(query) || privateText(query) || /^(?:doi:|10\.\d{4,})/i.test(query.trim())) fail('invalid');
    request = '/api/search?' + new URLSearchParams({q: query.trim(), type: 'dataset', fq: 'publicationStatus:Published', per_page: limit});
  }
  const response = await read(origin + request);
  if (response?.status === 'ERROR') fail('unavailable');
  if (response?.status !== 'OK' || !object(response.data)) fail('schema');
  if (requested) return [release(response.data, requested)];
  return verifiedPage(response.data.items,limit,result,page);
}
