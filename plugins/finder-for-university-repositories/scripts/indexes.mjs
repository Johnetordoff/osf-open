// Indexes are queried with fixed repository IDs. Never follow a result or campus URL.
const ALEX = "https://api.openalex.org/works";
const AIRE = "https://api.openaire.eu/graph/v4/research-products";
const KEY = /^[a-zA-Z0-9_]{1,64}::[a-zA-Z0-9._-]{1,128}$/;
const sourceID = /^S[1-9][0-9]{0,19}$/;
const workID = /^W[1-9][0-9]{0,19}$/;
const clean = (v,max=250) => typeof v === "string"
  ? v.replace(/<[^>]{1,500}>/g," ").replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/gu," ")
    .replace(/(?:https?:\/\/|www\.)\S+|\S+@\S+/ig,"[link omitted]").replace(/\s+/g," ").trim().slice(0,max) : "";

function check(value,code="schema") {
  if (!value) throw Error(code);
}

// Prefer a persistent handle over a publisher DOI where both are reported for one source.
// Only return a resolver link with a plain identifier. The API record always remains available.
function resolver(urls) {
  let doi;
  for (const url of urls) {
    if (typeof url!=="string" || url.length>350 || url.includes("..") || url.includes("/./")) continue;
    const handle = url.match(/^https?:\/\/hdl\.handle\.net\/(\d+(?:\.\d+)*\/[a-z0-9._/-]+)$/i);
    if (handle) return "https://hdl.handle.net/"+handle[1];
    const match = url.match(/^https?:\/\/(?:dx\.)?doi\.org\/(10\.\d{4,9}\/[a-z0-9._()/-]+)$/i);
    if (match) doi = "https://doi.org/"+match[1];
  }
  return doi ?? null;
}

function citation(id,title,authors,date,url,locations) {
  const name = clean(title,500);
  check(name && Array.isArray(authors));
  return {id,title:name,authors:authors.slice(0,12).map(x=>clean(x,150)).filter(Boolean),
    authorCount:authors.length,date:clean(date,30)||null,url,resolver:resolver(locations)};
}
function alexRecord(hit,source) {
  const id = typeof hit?.id==="string" && hit.id.match(/^https:\/\/openalex\.org\/(W[1-9][0-9]{0,19})$/)?.[1];
  check(id && Array.isArray(hit.locations) && Array.isArray(hit.authorships??[]));
  const locations = hit.locations.filter(l=>l?.source?.id==="https://openalex.org/"+source && l.source.type==="repository");
  check(locations.length);
  return citation(id, hit.display_name, (hit.authorships??[]).map(a=>a?.author?.display_name),
    hit.publication_date,hit.id,locations.map(l=>l.landing_page_url));
}
function aireRecord(hit,source) {
  check(typeof hit?.id==="string" && KEY.test(hit.id) && Array.isArray(hit.instances) && Array.isArray(hit.authors??[]));
  const locations = hit.instances.filter(i=>i?.hostedBy?.key===source);
  check(locations.length);
  return citation(hit.id,hit.mainTitle,(hit.authors??[]).map(a=>a?.fullName),hit.publicationDate,
    AIRE+"/"+hit.id,locations.flatMap(l=>Array.isArray(l.urls)?l.urls:[]));
}

export async function indexed({route,id:source},args,read) {
  const alex = route==="OpenAlex";
  check(typeof source==="string" && (alex ? sourceID.test(source) : route==="OpenAIRE" && KEY.test(source)), "invalid");
  const {query,limit,id}=args;
  const endpoint=alex?ALEX:AIRE;
  const parse=hit=>alex?alexRecord(hit,source):aireRecord(hit,source);
  const fields=alex?"id,display_name,publication_date,authorships,locations":"id,mainTitle,publicationDate,authors.fullName,instances";
  if (id!==undefined) {
    check(typeof id==="string" && (alex?workID:KEY).test(id),"invalid");
    const response = await read(endpoint+"/"+id+(alex?"?select="+fields:""));
    const hit = parse(response);
    check(hit.id===id);
    return [hit];
  }
  const options = alex ? {filter:"locations.source.id:"+source,per_page:limit}
                       : {filter:"instances.hostedBy.key:"+source,page_size:limit};
  const response=await read(endpoint+"?"+new URLSearchParams({...options,search:query,select:fields}));
  check(Array.isArray(response?.results) && response.results.length<=limit);
  const records=response.results.map(parse);
  check(new Set(records.map(x=>x.id)).size===records.length);
  return records;
}
