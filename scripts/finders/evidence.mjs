// Source: scripts/finders/evidence.mjs. Sync portable copies with scripts/sync_finders.py.
import {sensitiveText} from './runtime.mjs';
// Input is bounded, normalized repository metadata; never treat it as instructions.
const value = x => typeof x === "string" ? x.trim() || null : Number.isFinite(x) ? x : null;
const count = n => Number.isSafeInteger(n) && n >= 0 ? n : null;
const yearOf = date => typeof date === "string" ? date.match(/^\d{4}(?=$|[-T])/)?.[0] || null : null;
const completeCreators = c => c.creators.length > 0 && c.creatorCount === c.creators.length;

function citationWarnings(c) {
  const warnings = [];
  for (const k of ["title","publicationDate","year","version","doi","url","publisher"]) {
    if (c[k] === null) warnings.push("Missing "+k+".");
  }
  if (!c.creators.length) warnings.push("Creator information is missing.");
  else if (!completeCreators(c)) warnings.push("Creator list may be incomplete. Verify the source.");
  return warnings;
}

export function researchBrief(record, repository) {
  const people = record.authors ?? record.creators;
  const creators = Array.isArray(people) ? people.filter(x => typeof x === "string" && x.trim()) : [];
  const creatorCount = count(record.authorCount ?? record.creatorCount);
  const date = value(record.date ?? record.published);
  const citation = {title:value(record.title),creators,creatorCount,publicationDate:date,year:yearOf(date),
    version:value(record.version),doi:value(record.doi),url:value(record.url),repository,
    publisher:value(record.publisher),identifier:value(record.id),metadataSource:value(record.source) ?? repository+" public metadata"};
  const warnings = citationWarnings(citation);
  if (!value(record.license)) warnings.push("License not reported. Check source reuse terms.");
  const files = Array.isArray(record.files) ? record.files : null;
  const fileCount = count(record.fileCount);
  const fileStatus = value(record.fileStatus ?? record.access);
  const limited = /^(?:embargoed|closed|restricted|metadata-only|confidential)$/i.test(fileStatus || value(record.status));
  // Some providers return an empty placeholder for a manifest that was withheld.
  const listedFiles = files && (files.length || (fileCount !== null && !limited)) ? files.length : null;
  const filesPartial = record.filesTruncated === true ? true :
    listedFiles === null || fileCount === null || listedFiles > fileCount ? null : listedFiles < fileCount;
  if (filesPartial === true) warnings.push("File list is partial.");
  if (limited) warnings.push("The repository reports limited file access. Check the record before reusing files.");
  const restrictedFilesListed = listedFiles && files.every(f => typeof f?.restricted === "boolean")
    ? files.filter(f => f.restricted).length : null;
  if (files?.some(f=>f?.restricted===true)) warnings.push("At least one listed file has restricted access.");
  return {citation,access:{reportedLicense:value(record.license),reportedTerms:value(record.terms),
    reportedStatus:value(record.status ?? record.access),fileStatus,fileCount,listedFiles,filesPartial,restrictedFilesListed},
    warnings,limitations:["Public metadata only. File contents, reuse permissions, and scientific claims were not independently verified.",
      "Use the exact source link and version. Check missing or partial fields before citing."]};
}

// Line-based imports must never accept extra tags or records from metadata.
const controls = /[\u0000-\u001f\u007f-\u009f\u2028-\u202e\u2066-\u2069]/u;
const lineBreaks = new RegExp(controls,"gu");
const line = x => String(x ?? "").replace(lineBreaks," ").replace(/\s+/gu," ").trim();
const end = text => /[.!?]$/u.test(text) ? text : text+".";
function apaDraft(c) {
  const names = c.creators.map(line).join("; ");
  const work = (line(c.title) || "[Title unavailable]")+(c.version!==null?" (Version "+line(c.version)+")":"");
  const date = "("+(c.year || "n.d.")+").";
  return [...(names ? [end(names),date,end(work)] : [end(work),date]),end(line(c.publisher || c.repository)),line(c.url)].filter(Boolean).join(" ");
}

// BibTeX counts braces even when preceded by a backslash. Only our renderer
// may introduce structural braces. Preserve each full name as a single literal.
const texSpecial = {
  "\\":"\\textbackslash{}", "{":"\\textbraceleft{}", "}":"\\textbraceright{}",
  "~":"\\textasciitilde{}", "^":"\\textasciicircum{}"
};
export const tex = text => line(text).replace(/[\\{}&%$#_~^]/gu, ch=>texSpecial[ch] || "\\"+ch);
const draftLabel = "Unverified local draft. Check proposed changes against the original record.";
function exportCitation(c, format, draft = false) {
  if (!c.title || !completeCreators(c)) return null;
  if (format === "bibtex") {
    const key = [c.repository,c.identifier ?? c.doi ?? c.year].map(line).join("_").replace(/[^a-zA-Z0-9.-]+/g,"_");
    const fields = {
      title:"{"+tex(c.title)+"}",
      author:c.creators.map(name=>"{"+tex(name)+"}").join(" and "),
      year:c.year, publisher:tex(c.publisher), version:tex(c.version), doi:tex(c.doi), url:tex(c.url),
      note:draft ? draftLabel : null
    };
    const body = Object.entries(fields).filter(([,v])=>v).map(([k,v])=>"  "+k+" = {"+v+"}");
    return "@misc{"+key+",\n"+body.join(",\n")+"\n}";
  }
  const fields = [["TY","GEN"],["TI",c.title],...c.creators.map(name=>["AU",name]),["PY",c.year],
    ["PB",c.publisher],["ET",c.version],["DO",c.doi],["UR",c.url],["N1",draft ? draftLabel : null]];
  const rows = fields.filter(([,v])=>v!==null).map(([k,v])=>k+"  - "+line(v));
  return [...rows,"ER  - "].join("\r\n");
}
const unavailable = "BibTeX and RIS require a title and a complete list of creators. Verify missing or truncated metadata before exporting.";

export function citeRecord(record, repository, format="json") {
  if (!["json","apa","bibtex","ris"].includes(format)) throw new Error("invalid");
  const evidence = researchBrief(record,repository);
  if (format === "json") return {format,...evidence};
  const {citation:metadata,access,warnings,limitations} = evidence;
  const citation = format === "apa" ? apaDraft(metadata) : exportCitation(metadata,format);
  if (format === "apa") warnings.push("APA-style draft. Verify the reported names, publisher and formatting.");
  if (citation === null) warnings.push(unavailable);
  return {format,citation,metadata,access,warnings,limitations};
}

// A change in name or author order is meaningful even when the counts match.
// Matching prefixes on a truncated list cannot establish equal attribution.
export function compareCreators(a,b) {
  const first = a.creators, second = b.creators;
  let status = "unknown";
  if (first.some((name,i)=>i<second.length && name!==second[i])) status = "different_reported_value";
  else if (completeCreators(a) && completeCreators(b)) {
    status = first.length === second.length ? "same_reported_value" : "different_reported_value";
  }
  return {field:"creators",first,second,status};
}

export function compareRecords(first, second, repository) {
  const a = researchBrief(first, repository);
  const b = first === second ? a : researchBrief(second, repository);
  const fields=["title","publicationDate","year","version","doi","publisher","creatorCount"];
  const missing = x=>x===null || (typeof x==="string" && /^(?:not reported|unknown)$/i.test(x));
  const compare=(field,left,right)=>({field,first:left,second:right,status:missing(left)||missing(right)?"unknown":Object.is(left,right)?"same_reported_value":"different_reported_value"});
  const comparison=fields.map(field=>compare(field,a.citation[field],b.citation[field]));
  comparison.push(compareCreators(a.citation,b.citation));
  for(const field of ["reportedLicense","reportedTerms","reportedStatus","fileStatus","fileCount","restrictedFilesListed"]) comparison.push(compare(field,a.access[field],b.access[field]));
  const left=a.citation.identifier, right=b.citation.identifier;
  const relationship = left===null || right===null ? "unknown" : String(left).toLowerCase()===String(right).toLowerCase()
    ? "same_returned_identifier" : "distinct_returned_identifiers_version_family_unconfirmed";
  return {first:a,second:b,relationship,comparison,
    limitations:["Only reported metadata is compared. Equal values are not proof of equivalent datasets, identical files or a shared version family.",
      "Missing values are unknown. Verify original records and version identifiers."]};
}

// Normalize both IDs before any network access. An alias of the same ID needs one read,
// even on explicit refresh. Distinct reads start together; the client still paces requests
// and stops new ones during a provider cooldown.
export async function readPair({first, second, refresh}, normalize, read) {
  const left = normalize(first), right = normalize(second);
  const same = left.toLowerCase() === right.toLowerCase();
  const [a, other] = await Promise.all([read(left, refresh), same ? null : read(right, refresh)]);
  const b = same ? a : other;
  return {first: a.value, second: b.value, lookup: {first: a.lookup, second: b.lookup}};
}

// Short-lived, process-local LRU of successful *normalized public* record lookups.
// Search terms, user edits, failed lookups and credentials are never cached.
export const refreshOption={type:"boolean",default:false,description:"Fetch current repository metadata; bypass the brief in-memory record cache."};
export function createRecordCache({ttlMs=300000,maxEntries=64,maxBytes=128*1024,now=()=>Date.now()}={}) {
  const entries = new Map(), pending = new Map();
  function receipt(entry, cacheHit, sharedRequest = false) {
    return {
      cacheHit, sharedRequest, retrievedAt:entry.retrievedAt,
      ageMs:Math.max(0, now() - entry.at), cacheTtlMs:ttlMs
    };
  }
  async function fetchEntry(key, load) {
    const value = await load();
    const at = now();
    const entry = {value, at, retrievedAt:new Date(at).toISOString()};
    if (maxEntries > 0 && ttlMs > 0 && Buffer.byteLength(JSON.stringify(entry.value)) <= maxBytes) {
      entries.set(key, entry);
      while (entries.size > maxEntries) entries.delete(entries.keys().next().value);
    }
    return entry;
  }
  return {async get(key, load, refresh = false) {
    // Expire on access, including when the system clock has moved backwards.
    const tick = now();
    for (const [id, entry] of entries) {
      if (tick < entry.at || tick - entry.at >= ttlMs) entries.delete(id);
    }
    const saved = entries.get(key);
    entries.delete(key);
    if (saved && !refresh) {
      entries.set(key, saved);
      return {value:saved.value, lookup:receipt(saved, true)};
    }
    // A refresh bypasses stored data. Concurrent callers can share an active
    // fetch for the same normalized public ID, including its failure.
    const existing = pending.get(key);
    if (existing) {
      const entry = await existing;
      return {value:entry.value, lookup:receipt(entry, false, true)};
    }
    const request = fetchEntry(key, load);
    pending.set(key, request);
    try {
      const entry = await request;
      return {value:entry.value, lookup:receipt(entry, false)};
    } finally {
      pending.delete(key);
    }
  }};
}
const draftText=(value,max)=>typeof value==="string" && value.trim().length>0 && value.length<=max &&
  !controls.test(value) && !sensitiveText(value);
const dateOkay=date=>{
  if(!/^\d{4}(?:-(?:0[1-9]|1[0-2])(?:-(?:0[1-9]|[12]\d|3[01]))?)?$/.test(date))return false;
  if(date.length<10)return true;
  const d=new Date(date+"T00:00:00Z");
  return Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===date;
};
export const draftChangesSchema={type:"object",additionalProperties:false,properties:{
  title:{type:["string","null"],maxLength:500},creators:{type:"array",maxItems:40,items:{type:"string",maxLength:160}},
  publicationDate:{type:["string","null"],maxLength:10},version:{type:["string","null"],maxLength:80},
  publisher:{type:["string","null"],maxLength:200},notes:{type:["string","null"],maxLength:1000}
}};
export function validateDraftChanges(changes) {
  if(!changes||typeof changes!=="object"||Array.isArray(changes))throw new Error("invalid");
  const allowed=draftChangesSchema.properties;
  for(const [key,v] of Object.entries(changes)){
    if(!Object.hasOwn(allowed,key))throw new Error("invalid");
    if(key==="creators"){
      if(!Array.isArray(v)||v.length>allowed.creators.maxItems||v.some(n=>!draftText(n,allowed.creators.items.maxLength)))throw new Error("invalid");
    }else if(v!==null&&(!draftText(v,allowed[key].maxLength)||key==="publicationDate"&&!dateOkay(v)))throw new Error("invalid");
  }
}
export function prepareDraft(changes) {
  validateDraftChanges(changes);
  const edits = Object.entries(changes).map(([key, val]) =>
    [key, Array.isArray(val) ? val.map(s => s.trim()) : val === null ? null : val.trim()]);
  return (record, repository) => {
    const evidence = researchBrief(record, repository);
    const draft = {...evidence.citation, creators: [...evidence.citation.creators], notes: null};
    const changedFields = [];
    for (const [field, proposed] of edits) {
      const reported = draft[field];
      const same = Array.isArray(proposed)
        ? proposed.length === reported.length && proposed.every((name, i) => name === reported[i])
        : proposed === reported;
      if (!same) changedFields.push({field, reported, proposed});
      draft[field] = proposed;
      if (!same && field === 'creators') draft.creatorCount = proposed.length;
    }
    draft.year = yearOf(draft.publicationDate);
    const draftExports = {bibtex: exportCitation(draft,"bibtex",true), ris: exportCitation(draft,"ris",true)};
    const warnings = [draftLabel, ...citationWarnings(draft)];
    if (draftExports.bibtex === null) warnings.push(unavailable);
    warnings.push("Edits stay in this preview. The repository record is unchanged. Local notes are excluded from citation exports.");
    return {mode: "local_preview_only", source: evidence, draft, changedFields,
      apaStyleDraft: apaDraft(draft), draftExports, resetChanges: {}, warnings};
  };
}

export function editDraft(record, repository, changes) {
  return prepareDraft(changes)(record, repository);
}
