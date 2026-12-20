import {clean, serveRepository} from './repository.mjs';

// Harvard Dataverse Search and Native APIs. Use published versions exclusively.
function normalize(id) {
  if (typeof id !== "string" || id.length > 320) throw new Error("invalid");
  const pid = id.trim().replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/|https:\/\/dataverse\.harvard\.edu\/dataset\.xhtml\?persistentId=doi(?::|%3a))/i,"").replace(/%2f/ig,'/');
  if (!/^10\.\d{4,9}\/[A-Z0-9][A-Z0-9_./-]{1,170}$/i.test(pid) || pid.includes("..")) throw new Error("invalid");
  return pid;
}
const landing = doi => "https://doi.org/" + doi;
async function search(requestJSON, query, limit, page) {
  const params=new URLSearchParams({q:query,type:"dataset",fq:"publicationStatus:Published",per_page:String(limit),start:String((page-1)*limit),show_relevance:"false", show_facets:"false"});
  const body=await requestJSON("https://dataverse.harvard.edu/api/search?"+params);
  if(body?.status!=="OK" || !Array.isArray(body.data?.items)) throw new Error("schema");
  return {rows:body.data.items, total:body.data.total_count, parse:item => {
    if(item.type!=="dataset" || item.versionState && item.versionState!=="RELEASED") throw new Error("schema");
    const id=normalize(item.global_id);
    return {id,doi:id,url:landing(id),title:clean(item.name,450),published:clean(item.published_at,40)||null,
      authors:Array.isArray(item.authors)?item.authors.slice(0,8).map(x=>clean(x,160)):[],authorCount:Array.isArray(item.authors)?item.authors.length:null,
      fileCount:Number.isSafeInteger(item.fileCount)?item.fileCount:null};
  }};
}
async function record(requestJSON, pid) {
  const body=await requestJSON("https://dataverse.harvard.edu/api/datasets/:persistentId/versions/:latest-published?"+new URLSearchParams({persistentId:"doi:"+pid}));
  const d=body?.data;
  if (body?.status!=="OK" || d?.versionState!=="RELEASED" || !Number.isInteger(d.versionNumber) || !Number.isInteger(d.versionMinorNumber)) throw new Error("unavailable");
  const doi=normalize(d.datasetPersistentId);
  if(doi.toLowerCase()!==pid.toLowerCase())throw new Error("schema");
  const fields=d.metadataBlocks?.citation?.fields;
  if(!Array.isArray(fields)) throw new Error("schema");
  const field=k=>fields.find(x=>x?.typeName===k)?.value;
  const title=clean(field("title"),450);
  if(!title)throw new Error("schema");
  const reported=field("author");
  const authors=Array.isArray(reported)?reported:[], files=Array.isArray(d.files)?d.files:null;
  return {id:doi,doi,url:landing(doi),title,authors:authors.slice(0,30).map(a=>clean(a?.authorName?.value,160)).filter(Boolean),
    authorCount:Array.isArray(reported)?authors.length:null,version:d.versionNumber+"."+d.versionMinorNumber,published:clean(d.releaseTime,40)||null,
    license:clean(d.license?.name||d.license?.uri||(typeof d.license==="string" ? d.license : null),200)||null,
    terms:clean(d.termsOfUse,350)||null,summary:clean(field("dsDescription")?.[0]?.dsDescriptionValue?.value,1400)||null,
    fileCount:files?.length??null,files:(files||[]).slice(0,25).map(f=>({
      name:clean(f?.label||f?.dataFile?.filename,230)||null,
      size:Number.isSafeInteger(f?.dataFile?.filesize)&&f.dataFile.filesize>=0?f.dataFile.filesize:null,
      restricted:typeof f?.restricted==="boolean"?f.restricted:typeof f?.dataFile?.restricted==="boolean"?f.dataFile.restricted:null
    }))};
}

await serveRepository({
  key: 'harvard_dataverse',
  name: 'Harvard Dataverse',
  idHelp: 'A public Harvard Dataverse dataset DOI, with or without a doi: or https://doi.org/ prefix.',
  origin: 'https://dataverse.harvard.edu',
  normalize, search, record
});
