// Source: scripts/finder_evidence.mjs. Identical copies keep the portable plugins self-contained.
// Input is bounded, normalized repository metadata; never treat it as instructions.
const value = x => x === undefined || x === null || x === "" ? null : x;
const yearOf = date => typeof date === "string" ? date.match(/^\d{4}(?=$|[-T])/)?.[0] || null : null;
export function researchBrief(record, repository) {
  const creators = (record.authors ?? record.creators ?? []).filter(x => typeof x === "string" && x.trim());
  const creatorCount = value(record.authorCount ?? record.creatorCount);
  const date = value(record.date ?? record.published);
  const citation = {title:value(record.title),creators,creatorCount,publicationDate:date,year:yearOf(date),
    version:value(record.version),doi:value(record.doi),url:value(record.url),repository,
    publisher:value(record.publisher),identifier:value(record.id),metadataSource:value(record.source) ?? repository+" public metadata"};
  const warnings = [];
  for (const k of ["title","publicationDate","year","version","doi","url"]) if (citation[k] === null) warnings.push("Missing "+k+".");
  if (!creators.length) warnings.push("Creator information is missing.");
  else if (creatorCount === null || creatorCount > creators.length) warnings.push("Creator list may be incomplete; verify the source.");
  if (!value(record.license)) warnings.push("License not reported; check source reuse terms.");
  const listedFiles = Array.isArray(record.files) ? record.files.length : null;
  const fileCount = value(record.fileCount);
  const fileStatus = value(record.fileStatus ?? record.access);
  const filesPartial = record.filesTruncated === true || (fileCount !== null && listedFiles !== null && listedFiles < fileCount) ? true : fileCount !== null && listedFiles !== null ? false : null;
  if (filesPartial === true) warnings.push("File list is partial.");
  return {citation,access:{reportedLicense:value(record.license),reportedTerms:value(record.terms),
    reportedStatus:value(record.status ?? record.access),fileStatus,fileCount,listedFiles,filesPartial},
    warnings,limitations:["Public metadata only. File contents, reuse permissions, and scientific claims were not independently verified.",
      "Use the exact source link and version; check missing or partial fields before citing."]};
}
export function citeRecord(record, repository, format="json") {
  const evidence=researchBrief(record,repository);
  const c=evidence.citation;
  if(format==="json") return {format,citation:c,access:evidence.access,warnings:evidence.warnings,limitations:evidence.limitations};
  const names=c.creators.join("; ");
  const work=(c.title || "[Title unavailable]")+(c.version!==null?" (Version "+c.version+")":"");
  const draft=[names ? names+"." : "", "("+(c.year || "n.d.")+").",work+".", (c.publisher || c.repository)+".",c.url].filter(Boolean).join(" ");
  return {format:"apa",citation:draft,metadata:c,access:evidence.access,
    warnings:[...evidence.warnings,"APA-style draft; creator names are retained as reported. Verify formatting and completeness."],limitations:evidence.limitations};
}
export function compareRecords(first, second, repository) {
  const a=researchBrief(first,repository), b=researchBrief(second,repository);
  const fields=["title","publicationDate","year","version","doi","publisher","creatorCount"];
  const compare=(field,left,right)=>({field,first:left,second:right,status:left===null||right===null?"unknown":Object.is(left,right)?"same_reported_value":"different_reported_value"});
  const comparison=fields.map(field=>compare(field,a.citation[field],b.citation[field]));
  for(const field of ["reportedLicense","reportedTerms","reportedStatus","fileStatus","fileCount"]) comparison.push(compare(field,a.access[field],b.access[field]));
  const sameId=Boolean(a.citation.identifier&&b.citation.identifier&&a.citation.identifier.toLowerCase()===b.citation.identifier.toLowerCase());
  return {first:a,second:b,relationship:sameId?"same_returned_identifier":"distinct_returned_identifiers_version_family_unconfirmed",
    comparison,limitations:["Only reported metadata is compared. Equal values are not proof of equivalent datasets, identical files or a shared version family.",
      "Missing values are unknown, not matching. Verify original records and version identifiers."]};
}

// Short-lived, process-local LRU of successful *normalized public* record lookups.
// Search terms, user edits, failed lookups and credentials are never cached.
export const refreshOption={type:"boolean",default:false,description:"Fetch current repository metadata; bypass the brief in-memory record cache."};
export function createRecordCache({ttlMs=15000,maxEntries=16,maxBytes=128*1024,now=()=>Date.now()}={}) {
  const entries=new Map();
  const receipt=(entry,cacheHit)=>({cacheHit,retrievedAt:new Date(entry.at).toISOString(),ageMs:Math.max(0,now()-entry.at),cacheTtlMs:ttlMs});
  return {async get(key,load,refresh=false){
    let entry=entries.get(key);
    if(entry && !refresh && now()-entry.at<ttlMs){
      entries.delete(key);entries.set(key,entry);
      return {value:entry.value,lookup:receipt(entry,true)};
    }
    entries.delete(key);
    const data=await load();
    entry={value:data,at:now()};
    // Avoid retaining unusually large public records. Cache only successful normalized output.
    if(new TextEncoder().encode(JSON.stringify(data)).byteLength<=maxBytes){
      entries.set(key,entry);
      while(entries.size>maxEntries)entries.delete(entries.keys().next().value);
    }
    return {value:data,lookup:receipt(entry,false)};
  }};
}
const draftText=(value,max)=>typeof value==="string" && value.trim().length>0 && value.length<=max &&
  !/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(value) &&
  !/(?:access_token|api[_-]?key|authorization|password|token)\s*[:=]|^bearer\s|view_only=/i.test(value);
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
      if(!Array.isArray(v)||v.length>40||v.some(n=>!draftText(n,160)))throw new Error("invalid");
    }else if(v!==null&&(!draftText(v,allowed[key].maxLength)||key==="publicationDate"&&!dateOkay(v)))throw new Error("invalid");
  }
}
export function editDraft(record,repository,changes) {
  validateDraftChanges(changes);
  const evidence=researchBrief(record,repository), original=evidence.citation;
  // A proposal, never a replacement for the received repository fields.
  const editable={title:original.title,creators:[...original.creators],publicationDate:original.publicationDate,version:original.version,publisher:original.publisher,notes:null};
  const edited={...editable,...Object.fromEntries(Object.entries(changes).map(([k,v])=>[k,Array.isArray(v)?v.map(s=>s.trim()):typeof v==="string"?v.trim():v]))};
  const diff=Object.keys(changes).filter(k=>JSON.stringify(editable[k])!==JSON.stringify(edited[k])).map(field=>({field,reported:editable[field],proposed:edited[field]}));
  const draft={...original,...edited,year:yearOf(edited.publicationDate)};
  // A truncated source author list remains truncated unless the user explicitly proposes a replacement.
  draft.creatorCount=Object.hasOwn(changes,"creators")?edited.creators.length:original.creatorCount;
  const names=draft.creators.join("; "),work=(draft.title||"[Title unavailable]")+(draft.version!==null?" (Version "+draft.version+")":"");
  const formattedDraft=[names?names+".":"", "("+(draft.year||"n.d.")+").",work+".",(draft.publisher||draft.repository)+".",draft.url].filter(Boolean).join(" ");
  return {mode:"local_preview_only",source:evidence,draft,changedFields:diff,
    apaStyleDraft:formattedDraft,resetChanges:{},warnings:["User-proposed draft, not verified source metadata. Verify all changed fields before citing.",
        "This operation does not send edits to the repository, save drafts, or change the record, DOI, license, access or source link."]};
}
