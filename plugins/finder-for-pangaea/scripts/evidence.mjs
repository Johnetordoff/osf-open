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
