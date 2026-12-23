// DSpace 7+ REST: https://github.com/DSpace/RestContract (search-endpoint.md, items.md).
// Archived, discoverable, non-withdrawn items under this repository's own handle prefix only.
const api=provider.origin+"/server/api";
function normalize(id){
  if(typeof id!=="string" || !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id)) throw new Error("invalid");
  return id.toLowerCase();
}
function values(metadata,field){
  const list=metadata[field];
  if(list===undefined) return null;
  if(!Array.isArray(list)) throw new Error("schema");
  return list.map(x=>x?.value);
}
function dspaceItem(item){
  if(item?.type!=="item" || item.inArchive!==true || item.discoverable!==true || item.withdrawn!==false) throw new Error("unavailable");
  const id=normalize(item.uuid), {handle,metadata}=item;
  if(!plain(metadata) || typeof handle!=="string" || !/^[0-9.]+\/[0-9A-Za-z._-]{1,60}$/.test(handle) || !handle.startsWith(provider.prefix+"/")) throw new Error("schema");
  const title=clean(values(metadata,"dc.title")?.[0],450);
  if(!title) throw new Error("schema");
  return {id,handle,url:"https://hdl.handle.net/"+handle,repositoryUrl:provider.origin+"/items/"+id,title,
    ...exactNames(values(metadata,"dc.contributor.author")),
    published:clean(values(metadata,"dc.date.issued")?.[0],40)||null};
}
async function search(query,limit,page){
  const data=await requestJSON(api+"/discover/search/objects?"+new URLSearchParams({query:keywords(query),dsoType:"item",size:String(limit),page:String(page-1)}));
  // Servers return searchResult. The published contract example spells it searchResults.
  const result=data?._embedded?.searchResult??data?._embedded?.searchResults;
  if(!plain(result)) throw new Error("schema");
  const total=result.page?.totalElements, rows=result._embedded?.objects??(total===0?[]:null);
  return {rows,total,parse:hit=>dspaceItem(hit._embedded?.indexableObject)};
}
async function record(input){
  const id=normalize(input);
  const row=dspaceItem(await requestJSON(api+"/core/items/"+id));
  if(row.id!==id) throw new Error("schema");
  return row;
}
