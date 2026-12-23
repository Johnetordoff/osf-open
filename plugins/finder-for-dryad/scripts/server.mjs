import {clean, serveRepository} from './repository.mjs';

// https://github.com/datadryad/dryad-app/blob/main/public/openapi.yml
// Direct public metadata requests only. Dryad hosts other DOI prefixes too,
// e.g. 10.6078/D18H32, so verify membership against Dryad's own response.
function normalize(id) {
  if (typeof id !== "string" || id.length > 240) throw new Error("invalid");
  const doi = id.trim().replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/|https:\/\/datadryad\.org\/dataset\/doi(?::|%3a))/i, "");
  if (!/^10\.\d{4,9}\/[a-z0-9][a-z0-9._-]{0,180}$/i.test(doi)) throw new Error("invalid");
  return doi.replace(/^10\.5061\/dryad\..+$/i, x => x.toLowerCase());
}

function dryadMetadata(row, detail) {
  if (!row || row.message || row.visibility && row.visibility !== "public" ||
      row.curationStatus && !/^(published|embargoed)$/i.test(row.curationStatus)) {
    throw new Error("unavailable");
  }
  let id;
  try { id = normalize(row.identifier); } catch { throw new Error("schema"); }
  const title = typeof row.title === "string" && clean(row.title, 500);
  if (!title) throw new Error("schema");
  const names = Array.isArray(row.authors) ? row.authors : [];
  const authors = names.slice(0, detail ? 40 : 5).map(a =>
    clean([a?.firstName, a?.lastName].filter(v => typeof v === "string").join(" ").trim() || a?.name || a?.organization, 160)
  ).filter(Boolean);
  const result = {
    id, title, doi: id, url: "https://doi.org/" + id,
    authors, authorCount: Array.isArray(row.authors) ? names.length : null,
    date: clean(row.publicationDate || "", 32) || null,
    version: Number.isSafeInteger(row.versionNumber) && row.versionNumber > 0 ? row.versionNumber : null,
    status: clean(row.curationStatus || "", 40) || null,
    license: typeof row.license === "string" ? clean(row.license, 240) : null
  };
  if (detail) {
    result.summary = clean(row.abstract || "", 1600) || null;
    result.keywords = Array.isArray(row.keywords)
      ? row.keywords.slice(0, 18).filter(k => typeof k === "string").map(k => clean(k, 100)) : [];
  }
  return result;
}

async function search(requestJSON, query, limit, page) {
  const params = new URLSearchParams({ q: query, per_page: String(limit), page: String(page) });
  const data = await requestJSON("https://datadryad.org/api/v2/search?" + params);
  const rows = data?._embedded?.["stash:datasets"];
  if (!Array.isArray(rows)) throw new Error("schema");
  return {rows, parse:row => dryadMetadata(row, false), total:data.total};
}

async function record(requestJSON, doi) {
  const data = await requestJSON("https://datadryad.org/api/v2/datasets/" + encodeURIComponent("doi:" + doi));
  const result = dryadMetadata(data, true);
  if (result.id.toLowerCase() !== doi.toLowerCase()) throw new Error("schema");
  return result;
}

await serveRepository({
  key: 'dryad',
  name: 'Dryad',
  idHelp: 'A Dryad dataset DOI, with or without a doi: or https://doi.org/ prefix.',
  origin: 'https://datadryad.org',
  interval: 2200, // Dryad allows 30 anonymous requests a minute, including the initial pair.
  normalize, search, record
});
