// Institution-scoped InvenioRDM public records. No file or draft endpoints.
function normalize(id){
  if(typeof id!=="string" || !/^[a-z0-9]{5}-[a-z0-9]{5}$/i.test(id)) throw new Error("invalid");
  return id.toLowerCase();
}
function invenioRecord(row){
  const id=normalize(row?.id);
  const m=row?.metadata;
  if(!m || row?.is_published!==true || row?.access?.record!=="public" || !clean(m.title,450)) throw new Error("unavailable");
  const doi=clean(row.pids?.doi?.identifier,200);
  if(!doi.toLowerCase().startsWith(provider.prefix.toLowerCase()+"/")||!/^10\.\d{4,9}\/[A-Z0-9][A-Z0-9._/-]+$/i.test(doi)||doi.split("/").some(p=>!p||p==="."||p==="..")) throw new Error("schema");
  const names=Array.isArray(m.creators)?m.creators:[];
  return {id,doi,url:provider.origin+"/records/"+id,title:clean(m.title,450),published:clean(m.publication_date,40)||null,
    version:clean(m.version,80)||null,authors:names.slice(0,30).map(x=>clean(x?.person_or_org?.name,160)).filter(Boolean),
    licenses:Array.isArray(m.rights)?m.rights.slice(0,10).map(x=>clean(x?.id,100)).filter(Boolean):[],
    fileAccess:row.access.files==="public"?"public":row.access.files==="restricted"?"restricted":"unknown"};
}
async function search(query,limit,page){
  const data=await requestJSON(provider.origin+"/api/records?"+new URLSearchParams({q:query,size:String(limit),page:String(page)}));
  if(!Array.isArray(data?.hits?.hits)||data.hits.hits.length>limit)throw new Error("schema");
  return data.hits.hits.map(invenioRecord);
}
async function record(input){
  const id=normalize(input);
  const row=invenioRecord(await requestJSON(provider.origin+"/api/records/"+id));
  if(row.id!==id)throw new Error("schema");
  return row;
}

