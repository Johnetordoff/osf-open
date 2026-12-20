import {clean, serveRepository} from './repository.mjs';

// Public Article endpoints only. Never follow a supplied URL or fetch linked files.
const figshareAPI = "https://api.figshare.com/v2/articles";
function normalize(id) {
  if (typeof id !== "string" || id.length > 1024) throw new Error("invalid");
  const raw = id.trim();
  const token = raw.replace(/^(?:(?:https:\/\/(?:dx\.)?doi\.org\/|doi:\s*)?10\.6084\/m9\.figshare\.)/i, "");
  if (/^[1-9]\d{0,14}(?:\.v[1-9]\d{0,5})?$/i.test(token)) return token.toLowerCase();
  const api = /^https:\/\/api\.figshare\.com\/v2\/articles\/([1-9]\d{0,14})(?:\/versions\/([1-9]\d{0,5}))?\/?$/i.exec(raw);
  if (api) return api[1] + (api[2] ? ".v" + api[2] : "");
  const article = /^https:\/\/(?:[a-z0-9-]+\.)*figshare\.com\/articles\/([^?#\\\s]+)\/?$/i.exec(raw);
  if (!article) throw new Error("invalid");
  const parts = article[1].replace(/\/$/, "").split("/");
  if (parts.some(s => !s || s === "." || s === ".." || /%(?:2f|5c|2e)/i.test(s))) throw new Error("invalid");
  // Current links end in /type/slug/id[/version]. Older links omit type and/or slug.
  if (parts.length > 2 && /^\d+$/.test(parts[0])) throw new Error("invalid");
  const numericTail = parts.length === 3 && /^\d+$/.test(parts[1]);
  const oldVersion = numericTail &&
    !/^(?:dataset|figure|media|fileset|poster|paper|presentation|thesis|code|metadata|preprint|journal_contribution|software|book|report|online_resource|other)$/i.test(parts[0]);
  // A type followed by two numbers can be a numeric slug or an omitted slug.
  if (numericTail && !oldVersion) throw new Error("invalid");
  const pinned = oldVersion || parts.length === 4 || (parts.length === 2 && /^\d+$/.test(parts[0]));
  const v = pinned ? parts.pop() : null;
  const key = parts.pop();
  if (parts.length > 2 || !/^[1-9]\d{0,14}$/.test(key) ||
      (v && !/^[1-9]\d{0,5}$/.test(v)) || parts.includes("versions")) throw new Error("invalid");
  return key + (v ? ".v" + v : "");
}
function figshareArticle(item, requested) {
  if (typeof item?.id !== "string" && !Number.isSafeInteger(item?.id)) throw new Error("schema");
  const key = String(item.id);
  const title = typeof item?.title === "string" ? clean(item.title, 400) : "";
  if (!/^[1-9]\d{0,14}$/.test(key) || !title || item.is_public === false ||
      /^(?:draft|private|withdrawn)$/i.test(item.status) || item.is_active === false) throw new Error("unavailable");
  const [expected, pin] = (requested || key).split(".v");
  if (key !== expected || (pin && String(item.version) !== pin)) throw new Error("unavailable");
  const id = requested || key;
  let url = figshareAPI + "/" + key + (pin ? "/versions/" + pin : "");
  for (const link of [item.url_public_html, item.figshare_url]) {
    if (typeof link !== "string" || !link.startsWith("https://")) continue;
    try {
      if (normalize(link) === id) { url = link; break; }
    } catch { /* Keep the verified API link if the publisher uses a custom domain. */ }
  }
  const doi = typeof item.doi === "string" && /^10\.\d{4,9}\/[-A-Za-z0-9._;()/:+]{1,200}$/i.test(item.doi) ? item.doi : null;
  if (doi && /^10\.6084\/m9\.figshare\.\d+(?:\.v\d+)?$/i.test(doi)) {
    const [doiKey, doiVersion] = normalize(doi).split(".v");
    if (doiKey !== key || (doiVersion && item.version && doiVersion !== String(item.version))) throw new Error("unavailable");
    if (pin && doiVersion === pin) url = "https://doi.org/" + doi;
  }
  return {id, title, url, doi, type: clean(item.defined_type_name || "", 80) || null,
          published: clean(item.published_date || "", 40) || null};
}
async function search(requestJSON, query, limit, page) {
  const rows = await requestJSON(figshareAPI + "/search", {
    method: "POST", body: JSON.stringify({search_for: query, page_size: limit, page})
  });
  if (!Array.isArray(rows)) throw new Error("unavailable");
  return {rows, parse:item => figshareArticle(item)};
}
async function record(requestJSON, requested) {
  const [key, pin] = requested.split(".v");
  const item = await requestJSON(figshareAPI + "/" + key + (pin ? "/versions/" + pin : ""));
  const citation = figshareArticle(item, requested);
  const writers = Array.isArray(item.authors) ? item.authors : [];
  const files = !item.is_confidential && !item.is_embargoed && Array.isArray(item.files) ? item.files : null;
  return {...citation,
    authors: writers.slice(0, 30).map(a => clean(a?.full_name || "", 120)).filter(Boolean),
    authorCount: Array.isArray(item.authors) ? writers.length : null, version: Number.isSafeInteger(item.version) ? item.version : null,
    modified: clean(item.modified_date || "", 40) || null,
    license: clean(item.license?.name || "", 160) || null,
    summary: clean(item.description || "", 1400) || null,
    fileCount: files?.length ?? null,
    fileStatus: item.is_confidential ? "confidential" : item.is_embargoed ? "embargoed" :
                files === null ? "not reported" : files.length > 25 ? "first 25" : "reported",
    files: (files || []).slice(0, 25).map(f => ({
      name: clean(f?.name || "", 220) || null,
      size: Number.isSafeInteger(f?.size) && f.size >= 0 ? f.size : null
    }))
  };
}

await serveRepository({
  key: 'figshare',
  name: 'Figshare',
  idHelp: 'Use an article ID, a .v version suffix, a Figshare DOI or an unambiguous article link.',
  origin: 'https://api.figshare.com',
  normalize, search, record
});
