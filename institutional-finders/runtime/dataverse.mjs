// Institutional Dataverse Search and Native APIs. Use published versions exclusively.
function normalize(id) {
  if (typeof id !== "string" || id.length > 320) throw new Error("invalid");
  const pid = id.trim().replace(/^(?:doi:\s*|https:\/\/doi\.org\/)/i,"");
  if (!/^10\.\d{4,9}\/[A-Z0-9][A-Z0-9_./-]{1,170}$/i.test(pid) || !pid.toLowerCase().startsWith(provider.prefix.toLowerCase()+"/") || pid.split("/").some(p=>!p || p==="." || p==="..")) throw new Error("invalid");
  return pid;
}
const landing = doi => "https://doi.org/" + doi;
// A provider with a collection shares its host with other institutions. Every request, lookups
// included, is limited to that collection, and its author names are returned verbatim.
async function search(query,limit,page) {
  const params=new URLSearchParams({q:provider.collection?keywords(query):query,type:"dataset",fq:"publicationStatus:Published",per_page:String(limit),start:String((page-1)*limit),show_relevance:"false", show_facets:"false"});
  return find(params,limit);
}
async function find(params,limit) {
  if(provider.collection) params.set("subtree",provider.collection);
  const body=await requestJSON(provider.origin+"/api/search?"+params);
  if(body?.status!=="OK" || !Array.isArray(body.data?.items) || body.data.items.length>limit) throw new Error("schema");
  return {rows:body.data.items,total:body.data.total_count,parse:item=>{
    if(item.type!=="dataset" || !clean(item.name,450) || !clean(item.published_at,40) || item.versionState && item.versionState!=="RELEASED") throw new Error("schema");
    const id=normalize(item.global_id);
    return {id,doi:id,url:landing(id),title:clean(item.name,450),published:clean(item.published_at,40)||null,
      ...(provider.collection?exactNames(item.authors):{authors:Array.isArray(item.authors)?item.authors.slice(0,8).map(x=>clean(x,160)):[],authorCount:Array.isArray(item.authors)?item.authors.length:null}),
      fileCount:count(item.fileCount)};
  }};
}
async function record(id) {
  const pid=normalize(id);
  if(provider.collection){
    // The version API does not say which collection holds a dataset, so look it up inside the collection.
    const {rows,parse}=await find(new URLSearchParams({q:'dsPersistentId:"doi:'+pid+'"',type:"dataset",fq:"publicationStatus:Published",per_page:"1",start:"0"}),1);
    if(!rows.length) throw new Error("unavailable");
    const row=parse(rows[0]);
    if(row.id.toLowerCase()!==pid.toLowerCase()) throw new Error("schema");
    return row;
  }
  const body=await requestJSON(provider.origin+"/api/datasets/:persistentId/versions/:latest-published?"+new URLSearchParams({persistentId:"doi:"+pid}));
  const d=body?.data;
  if (body?.status!=="OK" || d?.versionState!=="RELEASED" || !Number.isSafeInteger(d.versionNumber) || !Number.isSafeInteger(d.versionMinorNumber) || d.versionNumber<1 || d.versionMinorNumber<0) throw new Error("unavailable");
  const doi=normalize(d.datasetPersistentId);
  if(doi.toLowerCase()!==pid.toLowerCase())throw new Error("schema");
  const fields=d.metadataBlocks?.citation?.fields;
  if(!Array.isArray(fields)) throw new Error("schema");
  const field=k=>fields.find(x=>x?.typeName===k)?.value;
  const title=clean(field("title"),450);
  if(!title)throw new Error("schema");
  const authors=Array.isArray(field("author"))?field("author"):[], files=Array.isArray(d.files)?d.files:null;
  const restrictions=files?.map(f=>typeof f?.restricted==="boolean"?f.restricted:f?.dataFile?.restricted);
  return {id:doi,doi,url:landing(doi),title,authors:authors.slice(0,30).map(a=>clean(a?.authorName?.value,160)).filter(Boolean),
    authorCount:Array.isArray(field("author"))?authors.length:null,version:d.versionNumber+"."+d.versionMinorNumber,published:clean(d.releaseTime,40)||null,
    license:clean(d.license?.name||d.license?.uri||(typeof d.license==="string" ? d.license : null),200)||null,
    terms:clean(d.termsOfUse,350)||null,summary:clean(field("dsDescription")?.[0]?.dsDescriptionValue?.value,1400)||null,
    fileCount:files?.length??null,restrictedFileCount:restrictions?.every(x=>typeof x==="boolean")?restrictions.filter(Boolean).length:null};
}



