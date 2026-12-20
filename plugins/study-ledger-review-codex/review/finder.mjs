// Finder exact-record adapters. Public metadata only. Never dereference an input
// URL, a returned relation, or a file. Remote fields are untrusted display data.
const finderDOI = value => {
  if (typeof value !== "string" || value.length > 260) return "";
  const d = value.trim().replace(/^(?:doi:\s*|https:\/\/(?:dx\.)?doi\.org\/)/i, "");
  return /^10\.\d{4,9}\/[a-z0-9._;()+\/-]{1,210}$/i.test(d) &&
    d.split("/").every(p => p && p !== "." && p !== "..") ? d : "";
};
const finderOSF = value => typeof value === "string" &&
  /^(?:https:\/\/osf\.io\/(?:registrations\/|(?:registries|preprints)\/[a-z0-9_-]+\/)?|10\.\d{4,9}\/osf\.io\/)?([a-z0-9]{5,12}(?:_v[1-9]\d{0,5})?)\/?$/i.exec(value)?.[1]?.toLowerCase();
const finderList = value => Array.isArray(value) ? value.slice(0, 50) : [];
function requireFinder(test) {
  if (!test) throw new Error("Cannot verify this public record and version.");
}
function finderRoute(ref) {
  if (typeof ref === "string" && ref.length <= 320 && !/[\x00-\x1f\x7f]/.test(ref)) {
    const s = ref.trim();
    const zen = /^(?:zenodo:|https:\/\/zenodo\.org\/records?\/)([1-9]\d{0,14})\/?$/i.exec(s);
    if (zen) return ["Zenodo", zen[1], "https://zenodo.org/api/records/" + zen[1]];
    const fig = /^figshare:([1-9]\d{0,14})(?:\.v([1-9]\d{0,5}))?$/i.exec(s) ||
      /^https:\/\/figshare\.com\/articles\/(?:[a-z_]+\/[a-z0-9_-]+\/)?([1-9]\d{0,14})(?:\/([1-9]\d{0,5}))?\/?$/i.exec(s);
    if (fig) return ["Figshare", fig[1], "https://api.figshare.com/v2/articles/" + fig[1] +
      (fig[2] ? "/versions/" + fig[2] : ""), fig[2]];
    const d = finderDOI(s.replace(/^(?:dataverse:|crossref:|datacite:)/i, ""));
    if (d && /^dataverse:/i.test(s)) return ["Harvard Dataverse", d,
      "https://dataverse.harvard.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=" +
      encodeURIComponent("doi:" + d)];
    if (d && /^crossref:/i.test(s)) return ["Crossref", d, "https://api.crossref.org/works/" + d];
    if (d) return ["DataCite", d, "https://api.datacite.org/dois/" + d];
  }
  throw new Error("Use zenodo:ID, figshare:ID, dataverse:DOI, crossref:DOI or a public DataCite DOI.");
}

// Honor provider backoff in the current worker or local process, without logging identifiers.
const finderHolds = new Map();
async function finderJSON(source, url, fetcher) {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), 10000);
  const cap = 2 * 1024 * 1024;
  let status;
  try {
    if (Date.now() < finderHolds.get(source)) { status = 429; throw new Error(); }
    const res = await fetcher(url, {headers:{accept:"application/json"}, credentials:"omit",
      signal:abort.signal, redirect:"manual", referrerPolicy:"no-referrer"});
    status = res.status;
    if (res.status === 429 || res.status === 503) {
      const raw = res.headers.get("Retry-After") || "";
      const now = Date.now();
      finderHolds.set(source, Math.max(now + 60000, /^\d{1,9}$/.test(raw)
        ? now + Number(raw) * 1000 : Date.parse(raw) || 0));
    }
    if (res.status !== 200 || res.redirected || Number(res.headers.get("content-length")) > cap ||
        !/^application\/(?:[\w.+-]+\+)?json(?:;|$)/i.test(res.headers.get("content-type"))) throw new Error();
    const reader = res.body.getReader();
    const parts = [];
    let n = 0;
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      n += value.byteLength;
      if (n > cap) throw new Error();
      parts.push(value);
    }
    const bytes = new Uint8Array(n);
    let pos = 0;
    for (const part of parts) { bytes.set(part, pos); pos += part.length; }
    return JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
  } catch {
    const err = new Error(source + " could not confirm the record. Check the public identifier or try later.");
    if (status >= 400 && status <= 599) err.status = status;
    if (status === 429 || status === 503) err.retryAfter = Math.ceil((finderHolds.get(source) - Date.now()) / 1000);
    throw err;
  } finally {
    clearTimeout(timer);
    abort.abort();
  }
}

export async function lookupFinder(ref, fetcher = fetch) {
  let [source, id, api, pin] = finderRoute(ref);
  let item, indexed;
  try {
    item = await finderJSON(source, api, fetcher);
  } catch (e) {
    // A denied API request is never replayed. Independently check public DOI
    // metadata. Do not substitute a concept DOI, draft or unverified version.
    if (source !== "Zenodo" || e.status !== 403) throw e;
    indexed = id;
    [source, id, api] = finderRoute("doi:10.5281/zenodo." + indexed);
    item = await finderJSON(source, api, fetcher);
  }
  requireFinder(item && typeof item === "object");
  const same = value => finderDOI(value).toLowerCase() === id.toLowerCase();
  const exact = value => (Number.isSafeInteger(value) || typeof value === "string") && String(value) === id;
  let doi = id, title, url, version;
  const links = new Set();
  function add(value) {
    if (typeof value !== "string" || value.length > 260 || links.size >= 30) return;
    const d = finderDOI(value);
    if (d) links.add(d);
    else if (/^https:\/\/osf\.io\//i.test(value) && finderOSF(value)) links.add("https://osf.io/" + finderOSF(value) + "/");
  }
  if (source === "Zenodo") {
    const m = item.metadata;
    requireFinder(exact(item.id) && m && (item.is_published === true || item.status === "published" ||
      item.submitted === true) && item.is_published !== false && !item.is_deleted && !item.tombstone &&
      !/^(?:draft|deleted|withdrawn|unpublished)$/i.test(item.status));
    title = m.title;
    doi = finderDOI(item.doi || item.pids?.doi?.identifier || m.doi);
    if (/^10\.5281\/zenodo\./i.test(doi)) requireFinder(doi.toLowerCase() === "10.5281/zenodo." + id);
    version = m.version;
    url = "https://zenodo.org/records/" + id;
    for (const r of finderList(m.related_identifiers)) add(r?.identifier);
  } else if (source === "Figshare") {
    requireFinder(exact(item.id) && item.is_public !== false && item.is_active !== false &&
      !/^(?:draft|private|withdrawn|deleted)$/i.test(item.status) &&
      (!pin || item.version === pin || item.version === Number(pin)));
    title = item.title;
    doi = finderDOI(item.doi);
    version = item.version;
    if (/^10\.6084\/m9\.figshare\./i.test(doi)) {
      const token = doi.toLowerCase().slice("10.6084/m9.figshare.".length);
      requireFinder(token === id || token === id + ".v" + version);
    }
    url = pin && !doi.toLowerCase().endsWith(".v" + pin) ? api : undefined;
    for (const r of finderList(item.related_materials)) add(r?.identifier);
    for (const value of finderList(item.references)) add(value);
    add(item.resource_doi);
  } else if (source === "Harvard Dataverse") {
    const d = item.data;
    requireFinder(item.status === "OK" && d?.versionState === "RELEASED" && same(d.datasetPersistentId) &&
      Number.isInteger(d.versionNumber) && Number.isInteger(d.versionMinorNumber));
    version = d.versionNumber + "." + d.versionMinorNumber;
    const fields = finderList(d.metadataBlocks?.citation?.fields);
    const field = key => fields.find(f => f?.typeName === key)?.value;
    title = field("title");
    for (const r of finderList(field("publication"))) {
      add(r?.publicationIDNumber?.value);
      add(r?.publicationURL?.value);
    }
  } else if (source === "DataCite") {
    const d = item.data, a = d?.attributes;
    requireFinder(d?.type === "dois" && a?.state === "findable" && same(d.id) && same(a.doi));
    if (indexed) {
      const client = d.relationships?.client?.data;
      requireFinder(client?.type === "clients" && client.id === "cern.zenodo" &&
        ["https://zenodo.org/doi/" + id, "https://zenodo.org/records/" + indexed,
         "https://zenodo.org/record/" + indexed].includes(a.url) &&
        !finderList(a.relatedIdentifiers).some(r => r?.relationType === "HasVersion"));
      source = "DataCite (Zenodo DOI)";
      id = indexed;
    }
    title = a.titles?.[0]?.title;
    version = a.version;
    for (const r of finderList(a.relatedIdentifiers)) add(r?.relatedIdentifier);
  } else {
    const m = item.message;
    requireFinder(item.status === "ok" && same(m?.DOI));
    title = Array.isArray(m.title) && m.title[0];
    for (const rows of Object.values(m.relation || {}).slice(0, 30))
      for (const r of finderList(rows)) add(r?.id);
  }
  requireFinder(typeof title === "string");
  title = title.slice(0, 4000).replace(/<[^<>]*>/g, " ").replace(/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g, " ")
    .replace(/\s+/g, " ").trim().slice(0, 500);
  requireFinder(title);
  const output = {source, id:pin ? id + ".v" + pin : id, title,
    url:url || (doi ? "https://doi.org/" + doi : api), doi, related:[...links]};
  if ((typeof version === "string" || Number.isSafeInteger(version)) &&
      /^[a-z0-9 ._+-]{1,48}$/i.test(version)) output.version = String(version);
  return output;
}

export function assessFinder(record, {doi, registration, preprint, title} = {}) {
  if (!record?.title) return {status:"missing", note:"No public record verified."};
  const expected = finderDOI(doi).toLowerCase(), found = finderDOI(record.doi).toLowerCase();
  if (expected && expected === found)
    return {status:"match", note:"Exact DOI match. This checks the identifier only."};
  const refs = [registration, preprint].map(finderOSF).filter(Boolean);
  for (const value of finderList(record.related)) {
    const d = finderDOI(value).toLowerCase();
    if ((expected && d === expected) || refs.includes(finderOSF(d || value)))
      return {status:"uncertain", note:"Related identifier listed. Check the relationship and version before linking studies."};
  }
  if (expected && found)
    return {status:"different", note:"Different DOIs. Related datasets, papers and versions often have distinct identifiers."};
  if (typeof title === "string" && title.trim().toLowerCase() === record.title.toLowerCase())
    return {status:"uncertain", note:"Titles agree. A matching title alone cannot establish identity."};
  return {status:"uncertain", note:"No exact DOI comparison or explicit relation available. Check the cited record."};
}
