// Ex Libris Primo VE, the public search behind Alma Digital and Alma Specto collections.
// tab and scope are library-specific. Until both are confirmed for this library nothing is sent.
// The response shape has not been checked against a live reply from these libraries.
function normalize(id){
  if(typeof id!=="string" || !/^alma\d{8,24}$/.test(id)) throw new Error("invalid");
  return id;
}
function settings(){
  if(!provider.tab || !provider.scope) throw new Error("unconfigured");
  return {vid:provider.vid,tab:provider.tab,scope:provider.scope,lang:"en"};
}
// Primo appends its own search key after "$$". The text before it is the displayed name.
const shown=list=>Array.isArray(list)?list.map(v=>typeof v==="string"?v.split("$$",1)[0]:v):undefined;
function primoRecord(doc){
  const pnx=doc?.pnx, id=normalize(pnx?.control?.recordid?.[0]);
  // A view can also list print holdings. Only digital repository objects qualify.
  if(!Array.isArray(doc.delivery?.deliveryCategory) || !doc.delivery.deliveryCategory.includes("Alma-D")) throw new Error("schema");
  const d=pnx.display, title=clean(shown(d?.title)?.[0],450);
  if(!title) throw new Error("schema");
  const others=exactNames(shown(d.contributor));
  return {id,url:provider.origin+"/discovery/fulldisplay?"+new URLSearchParams({docid:id,vid:provider.vid}),title,
    ...exactNames(shown(d.creator)),contributors:others.authors,contributorCount:others.authorCount,
    published:clean(d.creationdate?.[0],40)||null};
}
async function search(query,limit,page){
  // Commas and semicolons separate clauses in q, so only plain keywords are sent.
  const params=new URLSearchParams({...settings(),q:"any,contains,"+keywords(query),limit:String(limit),offset:String((page-1)*limit)});
  const data=await requestJSON(provider.origin+"/primaws/rest/pub/pnxs?"+params);
  return {rows:data?.docs,total:data?.info?.total,parse:primoRecord};
}
async function record(input){
  const id=normalize(input);
  const row=primoRecord(await requestJSON(provider.origin+"/primaws/rest/pub/pnxs/L/"+id+"?"+new URLSearchParams(settings())));
  if(row.id!==id) throw new Error("schema");
  return row;
}
