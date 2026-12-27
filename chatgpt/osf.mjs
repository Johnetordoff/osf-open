// Public, bounded JSON:API reads only. Never use a returned URL as a request target.
const api = "https://api.osf.io/v2/";
const collections = { project: "nodes", registration: "registrations", preprint: "preprints" };
const guid = /^[a-z0-9]{5,12}$/i;
const versioned = /^[a-z0-9]{5,12}(?:_v[1-9][0-9]{0,5})?$/i;
const fileId = /^[a-f0-9]{24}$/;
const version = "0.3.2";
const plain = (value) => typeof value === "string" && !/[\x00-\x1f\x7f-\x9f]/.test(value);
const object = (value) => value && typeof value === "object" && !Array.isArray(value);

export class OSFError extends Error {}
function check(ok, message = "Unexpected OSF response.") {
  if (!ok) throw new OSFError(message);
}

export async function readBounded(stream, cap) {
  check(stream);
  const reader = stream.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let text = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) return text + decoder.decode();
      cap -= value.length;
      if (cap < 0) {
        await reader.cancel();
        throw new OSFError("Response too large. Try fewer results.");
      }
      text += decoder.decode(value, { stream: true });
    }
  } finally {
    reader.releaseLock();
  }
}

async function read(path) {
  try {
    const res = await fetch(api + path, {
      headers: {
        Accept: "application/vnd.api+json",
        "User-Agent": "osf-open/" + version + " (+https://github.com/Johnetordoff/osf-open)",
      },
      redirect: "manual",
      signal: AbortSignal.timeout(10000),
    });
    if ([401, 403, 404, 410].includes(res.status)) throw new OSFError("Public OSF record unavailable.");
    if (res.status === 429) throw new OSFError("OSF rate limit reached. Please try again later.");
    check(res.ok, "OSF request failed. Please try again later.");
    const doc = JSON.parse(await readBounded(res.body, 4 * 1024 * 1024));
    check(object(doc) && Object.hasOwn(doc, "data"));
    return doc;
  } catch (e) {
    if (e instanceof OSFError) throw e;
    throw new OSFError("Could not read a response from OSF. Please try again later.");
  }
}

function valid(kind, id) {
  return plain(id) && (kind === "preprint" ? versioned : guid).test(id);
}
function recordId(kind, input) {
  const message = "Use a public OSF ID, matching OSF record or API link, or OSF registration DOI. " +
    "Omit credentials, queries and fragments.";
  check(plain(input) && input.length <= 512, message);
  // These collections also match the bare record ID syntax.
  check(!/^https:\/\/osf\.io\/(?:preprints|registries|registrations)\/?$/i.test(input), message);
  const paths = {
    project: /^https:\/\/osf\.io\/([a-z0-9]+)(?:\/overview)?\/?$/i,
    registration:
      /^https:\/\/osf\.io\/(?:(?:registrations|registries\/[a-z0-9_-]+)\/)?([a-z0-9]+)(?:\/overview)?\/?$/i,
    preprint: /^https:\/\/osf\.io\/(?:preprints\/[a-z0-9_-]+\/)?([a-z0-9_]+)\/?$/i,
  };
  const typed = /^https:\/\/api\.osf\.io\/v2\/(nodes|registrations|preprints)\/([a-z0-9_]+)\/?$/i.exec(input);
  if (typed) check(typed[1].toLowerCase() === collections[kind], message);
  const doi = kind === "registration"
    ? /^(?:https:\/\/doi\.org\/)?10\.17605\/osf\.io\/([a-z0-9]{5,12})\/?$/i.exec(input)
    : null;
  const id = typed?.[2] ?? doi?.[1] ?? paths[kind].exec(input)?.[1] ?? input;
  check(valid(kind, id), message);
  return id.toLowerCase();
}

// Keep the independently packaged Python and Worker clients in sync.
const privateQuery = /https?:\/\/|\S+@\S+\.\S+|\bbearer\s+|(?:view[_-]?only|token|api[_-]?key|client[_-]?secret|authorization|password|signature)\s*[:=]/i;
const privateLinkFields = new Set([
  "view_only", "viewonly", "key", "token", "access_token", "api_key", "apikey",
  "refresh_token", "id_token", "client_secret", "password", "authorization",
  "sig", "signature", "x_amz_signature", "x_goog_signature", "x_amz_security_token",
]);

function safeLink(link) {
  if (!plain(link) || link.length > 1024 || /[\s\\]/.test(link)) return false;
  try {
    const u = new URL(link);
    return (
      u.protocol === "https:" &&
      !u.port &&
      !u.username &&
      !u.password &&
      !/[=%]/.test(u.hash) &&
      ![...u.searchParams.keys()].some((k) =>
        privateLinkFields.has(k.toLowerCase().replaceAll("-", "_")),
      )
    );
  } catch {
    return false;
  }
}

function record(item, kind, detail) {
  const id = item?.id,
    a = item?.attributes,
    links = item?.links ?? {};
  check(valid(kind, id) && item.type === collections[kind] && object(a));
  check(a.public === true && !a.embargoed, "Public OSF record unavailable.");
  const data = {
    id,
    kind,
    url: "https://osf.io/" + id + "/",
    api_url: api + collections[kind] + "/" + id + "/",
    withdrawn: Boolean(a.withdrawn || a.date_withdrawn),
    truncated: false,
  };
  // Only cite a link that our own reader resolves to the exact same version.
  if (safeLink(links.html) && links.html.startsWith("https://osf.io/")) {
    try {
      if (recordId(kind, links.html) === id.toLowerCase()) data.url = links.html;
    } catch (e) {
      if (!(e instanceof OSFError)) throw e; // Retain the canonical URL.
    }
  }
  if (!detail) data.lookup = { kind, identifier: id };
  const sizes = {
    title: 512,
    description: detail ? 4000 : 400,
    date_registered: 64,
    date_published: 64,
    date_modified: 64,
    doi: 256,
    article_doi: 256,
    registration_supplement: 256,
  };
  for (const [key, limit] of Object.entries(sizes)) {
    if (typeof a[key] !== "string") continue;
    data[key] = a[key].slice(0, limit);
    if (a[key].length > limit) data.truncated = true;
  }
  if (safeLink(links.preprint_doi)) data.preprint_doi = links.preprint_doi;
  if (!detail || data.withdrawn) return data;

  for (const key of ["data_links", "prereg_links"]) {
    if (!Array.isArray(a[key])) continue;
    data[key] = a[key].slice(0, 10).filter(safeLink);
    if (data[key].length !== a[key].length) data.truncated = true;
  }
  if (object(a.registration_responses)) {
    const answers = Object.create(null);
    let remaining = 16000;
    for (let [key, value] of Object.entries(a.registration_responses)) {
      if (remaining <= 0 || Object.keys(answers).length >= 100) {
        data.truncated = true;
        break;
      }
      if (Array.isArray(value) && value.every((x) => typeof x === "string")) value = value.join("\n");
      if (typeof value !== "string" || key.length > 128 || key.length >= remaining) {
        data.truncated = true;
        continue;
      }
      answers[key] = value.slice(0, Math.min(remaining - key.length, 2000));
      remaining -= key.length + answers[key].length;
      if (value.length !== answers[key].length) data.truncated = true;
    }
    data.registration_responses = answers;
  }
  return data;
}

function file(row, parent) {
  const a = row?.attributes,
    id = row?.id;
  if (
    row?.type !== "files" ||
    typeof id !== "string" ||
    !fileId.test(id) ||
    a?.provider !== "osfstorage" ||
    !["file", "folder"].includes(a.kind) ||
    !plain(a.name) ||
    !a.name ||
    a.name.length > 512
  )
    return null;
  const html = "https://osf.io/" + parent.id + "/files/osfstorage/" + id;
  const download = "https://osf.io/download/" + id + "/";
  const entry = {
    id,
    name: a.name,
    kind: a.kind,
    size: Number.isSafeInteger(a.size) && a.size >= 0 ? a.size : null,
    modified: plain(a.date_modified) ? a.date_modified.slice(0, 64) : null,
    url: [html, html + "/"].includes(row.links?.html) ? row.links.html : api + "files/" + id + "/",
  };
  if (a.kind === "file" && row.links?.download === download) entry.download_url = download;
  return entry;
}

function contributor(row) {
  if (row?.type !== "contributors" || !object(row.attributes)) return null;
  const person = row.embeds?.users?.data;
  const embedded = person?.id;
  const related = row.relationships?.users?.data?.id;
  if (embedded != null && related != null &&
      (!valid("project", embedded) || !valid("project", related) ||
       embedded.toLowerCase() !== related.toLowerCase())) return null;
  const id = embedded ?? related ?? null;
  const name = person?.attributes?.full_name || row.attributes.unregistered_contributor;
  if (!plain(name) || !name.trim() || name.length > 512 || (id !== null && !valid("project", id)))
    return null;
  return {
    id,
    name,
    bibliographic: row.attributes.bibliographic === true,
    url: id ? "https://osf.io/" + id + "/" : null,
  };
}

function pageResult(doc, page, limit, select) {
  check(Array.isArray(doc.data));
  const rows = doc.data.slice(0, limit);
  const results = rows.map(select).filter(Boolean);
  const count = doc.meta?.total;
  const total = Number.isSafeInteger(count) && count >= 0 ? count : doc.links?.meta?.total;
  return {
    results,
    omitted: rows.length - results.length,
    page,
    next_page: doc.links?.next && page < 1000 ? page + 1 : null,
    total: Number.isSafeInteger(total) && total >= 0 ? total : null,
  };
}

export async function execute(name, args) {
  const { kind, identifier, query, folder_id, page = 1, limit = name === "osf_search" ? 5 : 10 } = args;
  check(
    Object.hasOwn(collections, kind) &&
      Number.isInteger(page) &&
      page >= 1 &&
      page <= 1000 &&
      Number.isInteger(limit) &&
      limit >= 1 &&
      limit <= 10,
    "Invalid tool arguments.",
  );
  const params = new URLSearchParams();
  if (name === "osf_search") {
    check(plain(query) && query.trim() && query.length <= 200, "Enter 1 to 200 printable characters.");
    check(!privateQuery.test(query),
      "Use public title keywords only. Omit URLs, email addresses and credentials.");
    params.set("filter[title][icontains]", query.trim());
  } else if (name === "osf_contributors") params.set("embed", "users");
  params.set("page[size]", String(limit));
  if (page !== 1) params.set("page", String(page));
  if (name === "osf_search") {
    const doc = await read(collections[kind] + "/?" + params);
    const seen = new Set();
    let malformed = false;
    const result = pageResult(doc, page, limit, row => {
      if (row?.attributes?.public !== true || row.attributes.embargoed) return null;
      if (row.type !== collections[kind] || !valid(kind, row.id)) {
        malformed = true;
        return null;
      }
      const key = row.id.toLowerCase();
      if (seen.has(key)) return null;
      seen.add(key);
      // Check all copies in this bounded response, even when a provider ignores
      // page size. Keep versions separate and never choose a winner by order.
      const hit = record(row, kind, false);
      const conflict = doc.data.some(other => {
        if (other === row || other?.type !== row.type || !valid(kind, other.id) ||
            other.id.toLowerCase() !== key) return false;
        if (other.attributes?.public !== true || other.attributes.embargoed) return true;
        const copy = record(other, kind, false);
        return ["withdrawn","title","doi","article_doi","preprint_doi","date_published","date_registered"]
          .some(field => hit[field] !== copy[field]);
      });
      if (conflict) {
        malformed = true;
        return null;
      }
      return hit;
    });
    // Preserve usable hits with a visible omission count. A broken response
    // without usable hits must not look like a successful empty search.
    check(!malformed || result.results.length > 0);
    return result;
  }

  const guid = recordId(kind, identifier);
  const doc = await read(collections[kind] + "/" + guid + "/");
  const source = record(doc.data, kind, true);
  const actual = source.id.toLowerCase();
  check(
    actual === guid || (kind === "preprint" && actual.split("_")[0] === guid),
    "OSF returned a different record.",
  );
  if (name === "osf_fetch") return source;
  check(!source.withdrawn, "The record was withdrawn.");
  const { id, url } = source;
  check(folder_id === undefined || fileId.test(folder_id), "Invalid OSF folder ID.");
  const files = name === "osf_files";
  const route = files ? "files/osfstorage/" + (folder_id ? folder_id + "/" : "") : "contributors/";
  const path = collections[kind] + "/" + id + "/" + route + "?" + params;
  const data = await read(path);
  return {
    id,
    kind,
    url,
    api_url: api + path,
    ...pageResult(data, page, limit, files ? (row) => file(row, source) : contributor),
  };
}
