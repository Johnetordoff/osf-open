import {compareEvidence} from "../review/engine.mjs";
// Public, bounded JSON:API reads only. Never use a returned URL as a request target.
const api = "https://api.osf.io/v2/";
const collections = { project: "nodes", registration: "registrations", preprint: "preprints" };
const guid = /^[a-z0-9]{5,12}$/i;
const versioned = /^[a-z0-9]{5,12}(?:_v[1-9][0-9]{0,5})?$/i;
const fileId = /^[a-f0-9]{24}$/;
const version = "0.3.2";
const plain = (value) => typeof value === "string" && !/[\x00-\x1f\x7f-\x9f]/.test(value);
const object = (value) => value && typeof value === "object" && !Array.isArray(value);

export class OSFError extends Error { constructor(message,reason="invalid_response"){super(message);this.reason=reason;} }
function check(ok, message = "Unexpected OSF response.",reason="invalid_response") {
  if (!ok) throw new OSFError(message,reason);
}

export async function readBounded(stream, cap, providerResponse = false) {
  check(stream);
  const reader = stream.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const decode = (value, options) => {
    try { return decoder.decode(value, options); }
    catch (e) {
      if (!providerResponse) throw e;
      throw new OSFError("OSF returned invalid UTF-8.");
    }
  };
  let text = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) return text + decode();
      cap -= value.length;
      if (cap < 0)
        throw new OSFError("Response too large. Try fewer results.","response_too_large");
      text += decode(value, { stream: true });
    }
  } catch (e) {
    try { await reader.cancel(); } catch {} // Preserve the original failure.
    throw e;
  } finally {
    reader.releaseLock();
  }
}

// Only retry one public GET with a short, valid server delay. The original
// deadline covers both requests and the pause. Never follow a response URL.
function retrySeconds(value, now = Date.now()) {
  if (!value) return null;
  if (/^[0-9]{1,9}$/.test(value)) return Math.max(1, Number(value));
  const ms = Date.parse(value);
  if (!Number.isFinite(ms) || new Date(ms).toUTCString() !== value) return null;
  return Math.max(1, Math.ceil((ms - now) / 1000));
}

// This gate is injected by the public Pages host and shares a single provider
// deadline across all of its routes. Direct/local users keep their existing 429 policy.
function providerError(status, wait, source, deferred = false) {
  const reason = deferred ? "provider_cooldown" : status === 429 ? "tool_rate_limit" : "upstream_http";
  const label = status === 429 ? "OSF rate limit reached." : "OSF service temporarily unavailable.";
  const guidance = wait === null ? " Try again later." : " Retry in " + wait + " seconds.";
  const err = new OSFError(label + guidance, reason);
  err.retryAfter = wait;
  if (source) err.retryAfterSource = source;
  if (!deferred) err.upstreamStatus = status;
  if (deferred) err.providerCooldown = true;
  if (status === 429) err.rateLimited = true;
  return err;
}

const unavailableRecord = "Public OSF record unavailable. The record may be private, missing or under embargo. Do not repeat this ID or try its files. Search by title with osf_search and copy the intended result's lookup object, including kind and version. Stop if there is no public match.";
async function discardResponse(res) {
  try { await res.body?.cancel(); } catch {} // Keep the provider verdict even if cleanup fails.
}
async function read(path, allowShortRetry, providerGate, collection = false) {
  try {
    const held = providerGate && await providerGate.current();
    if (held && held.until > Date.now())
      throw providerError(held.status, Math.ceil((held.until - Date.now()) / 1000), held.source, true);
    const deadline = Date.now() + 10000;
    const options = {
      headers: {
        Accept: "application/vnd.api+json",
        "User-Agent": "osf-open/" + version + " (+https://github.com/Johnetordoff/osf-open)",
      },
      redirect: "manual",
      signal: AbortSignal.timeout(10000),
    };
    let res = await fetch(api + path, options);
    if (res.status === 429) {
      const delay = retrySeconds(res.headers.get("Retry-After"));
      if (!providerGate && allowShortRetry && delay !== null && delay <= 2 && Date.now() + delay * 1000 < deadline) {
        await discardResponse(res);
        await new Promise(resolve => setTimeout(resolve, delay * 1000));
        res = await fetch(api + path, options);
      }
    }
    if (res.status === 429 || res.status === 503) {
      const status = res.status;
      const delay = retrySeconds(res.headers.get("Retry-After"));
      // A missing or malformed delay on a public-host throttle, or on a 503,
      // gets a conservative one-hour fallback. Never retry 503 in this read.
      const wait = delay ?? ((providerGate || status === 503) ? 3600 : null);
      const source = delay !== null ? "provider" : wait !== null ? "fallback" : undefined;
      if (providerGate && wait !== null)
        await providerGate.hold({until: Date.now() + wait * 1000, status, source});
      await discardResponse(res);
      throw providerError(status, wait, source);
    }
    if (!res.ok) {
      await discardResponse(res);
      if (!collection && [401, 403, 404, 410].includes(res.status))
        throw new OSFError(unavailableRecord, "record_unavailable");
      throw new OSFError("OSF request failed. Please try again later.", "upstream_http");
    }
    const text = await readBounded(res.body, 4 * 1024 * 1024, true);
    let doc;
    try { doc = JSON.parse(text); }
    catch { throw new OSFError("OSF returned invalid JSON."); }
    check(object(doc) && Object.hasOwn(doc, "data"));
    return doc;
  } catch (e) {
    if (e instanceof OSFError) throw e;
    throw new OSFError("Could not read a response from OSF. Please try again later.","upstream_network");
  }
}

function valid(kind, id) {
  return plain(id) && (kind === "preprint" ? versioned : guid).test(id);
}
function recordId(kind, input) {
  const message = "Invalid OSF identifier. Use osf_search with the public title and kind. Copy the matching lookup object or a clean https://osf.io/ record link. Omit private keys.";
  check(plain(input) && input.length <= 512, message,"invalid_identifier");
  // The collection names themselves fit the bare ID pattern.
  check(!/^https:\/\/osf\.io\/(?:preprints|registries|registrations)\/?$/i.test(input), message, "invalid_identifier");
  const paths = {
    project: /^https:\/\/osf\.io\/([a-z0-9]+)(?:\/overview)?\/?$/i,
    registration:
      /^https:\/\/osf\.io\/(?:(?:registrations|registries\/[a-z0-9_-]+)\/)?([a-z0-9]+)(?:\/overview)?\/?$/i,
    preprint: /^https:\/\/osf\.io\/(?:preprints\/[a-z0-9_-]+\/)?([a-z0-9_]+)\/?$/i,
  };
  // Accept only canonical, typed links on the already approved public API and
  // OSF registration DOI namespace. Reconstruct the target, never fetch input.
  const typedApi = /^https:\/\/api\.osf\.io\/v2\/(nodes|registrations|preprints)\/([a-z0-9_]+)\/?$/i.exec(input);
  if (typedApi) check(typedApi[1].toLowerCase() === collections[kind],
    "Record type does not match the public API link. Use the kind returned by osf_search.", "invalid_identifier");
  const doi = kind === "registration" && /^(?:https:\/\/doi\.org\/)?10\.17605\/osf\.io\/([a-z0-9]{5,12})\/?$/i.exec(input);
  const id = typedApi?.[2] ?? (doi ? doi[1] : undefined) ?? paths[kind].exec(input)?.[1] ?? input;
  check(valid(kind, id), message,"invalid_identifier");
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

function preregLink(value) {
  // Normalize only OSF registration DOIs. Never follow the supplied link.
  return plain(value) && /^10\.17605\/osf\.io\/[a-z0-9]{5,12}\/?$/i.test(value)
    ? "https://doi.org/" + value : value;
}

function record(item, kind, detail) {
  const id = item?.id,
    a = item?.attributes,
    links = item?.links ?? {};
  check(valid(kind, id) && item.type === collections[kind] && object(a));
  check(a.public === true && !a.embargoed, unavailableRecord, "record_unavailable");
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
    const candidates = a[key].slice(0, 10);
    data[key] = (key === "prereg_links" ? candidates.map(preregLink) : candidates).filter(safeLink);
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
      if (typeof value !== "string" || key.length > 128) {
        data.truncated = true;
        continue;
      }
      answers[key] = value.slice(0, Math.min(remaining, 2000));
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
  const total = [doc.meta?.total, doc.links?.meta?.total]
    .find(n => Number.isSafeInteger(n) && n >= 0);
  return {
    results,
    omitted: rows.length - results.length,
    page,
    next_page: doc.links?.next && page < 1000 ? page + 1 : null,
    total: total ?? null,
  };
}

export async function execute(name, args, allowShortRetry = true, providerGate = null) {
  if (name === "osf_compare") {
    const registration = recordId("registration", args.registration);
    const preprint = recordId("preprint", args.preprint);
    const lookup = async (kind, identifier) => {
      try { return await execute("osf_fetch", {kind, identifier}, allowShortRetry, providerGate); }
      catch (e) {
        if (e instanceof OSFError && e.reason === "record_unavailable")
          throw new OSFError("Could not read the public " + kind + " for comparison. Use osf_search with that kind and title. Only retry with a confirmed public lookup identifier.", e.reason);
        throw e;
      }
    };
    const plan = await lookup("registration", registration);
    const paper = await lookup("preprint", preprint);
    const data = compareRecords(plan, paper);
    // Preserve the established input schema. Only screen excerpts after identity is established.
    data.review_url = "https://study-ledger-research.pages.dev/review";
    if (data.link_status === "explicit") {
      const text = [plan.description,...Object.values(plan.registration_responses || {})].filter(Boolean).join("\n");
      data.screening = compareEvidence({text},{text:paper.description})
        .map(({key,status,note}) => ({key,status,note}));
      data.screening_scope = "Registration excerpts and preprint abstract only. Use osf_fetch to inspect the cited records and compare the full manuscript locally in Study Ledger Review. No inference of adherence.";
    }
    return data;
  }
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
    const doc = await read(collections[kind] + "/?" + params, allowShortRetry, providerGate, true);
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
  const doc = await read(collections[kind] + "/" + guid + "/", allowShortRetry, providerGate);
  const source = record(doc.data, kind, true);
  const actual = source.id.toLowerCase();
  check(
    actual === guid || (kind === "preprint" && actual.split("_")[0] === guid),
    "OSF returned a different record. Verify the public ID and try again.", "record_mismatch",
  );
  if (name === "osf_fetch") return source;
  check(!source.withdrawn, "The record was withdrawn.");
  const { id, url } = source;
  check(folder_id === undefined || fileId.test(folder_id), "Invalid OSF folder ID.");
  const files = name === "osf_files";
  const route = files ? "files/osfstorage/" + (folder_id ? folder_id + "/" : "") : "contributors/";
  const path = collections[kind] + "/" + id + "/" + route + "?" + params;
  let data;
  try { data = await read(path, allowShortRetry, providerGate); }
  catch (e) {
    if (e instanceof OSFError && e.reason === "record_unavailable")
      throw new OSFError(files
        ? "The public record was readable, but this OSF Storage directory is unavailable. " + (folder_id
          ? "Omit folder_id to list the root, then use only a returned folder ID."
          : "No public root listing is available. Use the record page and do not guess folder IDs.")
        : "The public record was readable, but its contributor listing is unavailable. Check the record page for attribution before citing.", e.reason);
    throw e;
  }
  return {
    id,
    kind,
    url,
    api_url: api + path,
    ...pageResult(data, page, limit, files ? (row) => file(row, source) : contributor),
  };
}

function calendarDay(s) {
  if (typeof s !== "string" || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}(T|$)/.test(s) || s.startsWith("0000"))
    return null;
  const day = s.slice(0, 10);
  const ms = Date.parse(day + "T00:00:00Z");
  return Number.isFinite(ms) && new Date(ms).toISOString().startsWith(day) ? ms : null;
}

export function compareRecords(plan, paper) {
  const cite = (record) => Object.fromEntries(
    ["id", "kind", "title", "url", "api_url", "doi", "preprint_doi", "article_doi",
     "date_registered", "date_published", "truncated", "withdrawn"]
      .filter(k => Object.hasOwn(record, k)).map(k => [k, record[k]]));
  const withdrawn = plan.withdrawn || paper.withdrawn;
  const matched = withdrawn ? null : (paper.prereg_links ?? []).find(link => {
    // Only recognize the canonical OSF DOI namespace in preregistration metadata.
    // The registration was fetched separately. Do not resolve user-supplied URLs.
    const doi = plain(link) && /^https:\/\/doi\.org\/10\.17605\/osf\.io\/([a-z0-9]{5,12})\/?$/i.exec(link);
    if (doi) return doi[1].toLowerCase() === plan.id.toLowerCase();
    try { return recordId("registration", link) === plan.id.toLowerCase(); }
    catch { return false; }
  }) ?? null;
  const start = calendarDay(plan.date_registered), end = calendarDay(paper.date_published);
  // Calendar arithmetic across unrelated records can mislead reviewers. Do not
  // report a registration/publication interval until the identity link is explicit.
  const days = withdrawn || !matched || start === null || end === null ? null : (end - start) / 86400000;
  const chronology_status = withdrawn ? "withdrawn" : !matched ? "unconfirmed_study_identity" :
    days === null ? "dates_unavailable" : days > 0 ? "registration_before_publication" :
    days < 0 ? "registration_after_publication" : "same_calendar_day";
  const gaps = [];
  if (withdrawn) gaps.push("Withdrawn record. Do not draw study conclusions.");
  else if (!matched) gaps.push("No matching public preregistration link found. Confirm study identity; date order is not interpretable as a registration/publication chronology.");
  if (plan.truncated || paper.truncated) gaps.push("Some source fields were omitted or shortened.");
  if (start === null || end === null) gaps.push("Registration or publication date unavailable.");
  if (days !== null && days < 0) gaps.push("The preprint posting date precedes registration; do not infer prospective preregistration.");
  if (days === 0) gaps.push("Same calendar day does not establish temporal ordering.");
  const fields = withdrawn ? [] : Object.entries(plan.registration_responses ?? {})
    .filter(([, v]) => v.trim()).map(([k]) => k);
  if (!fields.length) gaps.push("No readable registration answers available.");
  if (!paper.description?.trim() || withdrawn) gaps.push("No usable preprint summary available.");
  return {
    registration: cite(plan), preprint: cite(paper),
    link_status: withdrawn ? "withdrawn" : matched ? "explicit" : "unconfirmed",
    matching_prereg_link: matched,
    chronology_status,
    publication_minus_registration_days: days,
    registration_fields: fields, evidence_gaps: gaps,
    scope: "Calendar posting dates and explicit links only. A date gap is shown only for an explicit matching registration link. " +
           "Even registration before publication does not establish preregistration before data collection or adherence; check the full methods and outcomes.",
  };
}


