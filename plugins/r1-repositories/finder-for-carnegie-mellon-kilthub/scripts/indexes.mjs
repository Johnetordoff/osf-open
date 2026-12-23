// Indexes are queried with fixed repository IDs. Never follow a result or campus URL.
const ALEX = "https://api.openalex.org/works";
const AIRE = "https://api.openaire.eu/graph/v4/research-products";
const KEY = /^[a-zA-Z0-9_]{1,64}::[a-zA-Z0-9._-]{1,128}$/;
const sourceID = /^S[1-9][0-9]{0,19}$/;
const workID = /^W[1-9][0-9]{0,19}$/;
// Reject obvious credentials in both user keywords and returned public metadata.
export const privateText = value => /(?:\w+:\/\/|www\.|\S+@\S+\.\S+|(?:password|token|api[_-]?key|secret|authorization|signature|view[_-]?only)\s*[:=]|\bbearer\s)/i.test(value);
const clean = (v,max=250) => {
  if (typeof v!=="string" || v.length>8192) return "";
  const text=v.replace(/<[^>]{1,500}>/g," ").replace(/[\p{Cc}\p{Cf}]/gu," ").replace(/\s+/g," ").trim();
  return privateText(text) ? "" : text.slice(0,max).toWellFormed();
};

// Keep valid neighbors on mixed pages. Never return an unverifiable page as a successful empty search.
export function verifiedPage(rows,limit,parse,page) {
  check(Array.isArray(rows) && rows.length<=limit);
  const records=[], seen=new Set();
  let rejected;
  for (const row of rows) {
    let record;
    try { record=parse(row); }
    catch(e) {
      if(!["schema","unavailable"].includes(e.message))throw e;
      rejected??=e;
      continue;
    }
    const key=record.id.toLowerCase();
    check(!seen.has(key));
    seen.add(key);
    records.push(record);
  }
  if (rejected && !records.length) throw rejected;
  if (rejected && page) {
    page.omittedCount=rows.length-records.length;
    page.warnings=["Some matches were omitted because the source, identity or public metadata could not be verified."];
  }
  return records;
}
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

// The repository's own page, only for a profile that fixes the host. Files, queries and other hosts never qualify.
function landing(urls,host) {
  for (const value of urls) {
    if (typeof value!=="string" || value.length>350 || !URL.canParse(value)) continue;
    const u=new URL(value);
    if (/^https?:$/.test(u.protocol) && u.hostname===host && !u.port && !u.username && !u.password && !u.search && !u.hash &&
        /^\/[\w/~:-][\w/.~:-]*$/.test(u.pathname) && !/\.\w{2,5}$|\/(?:files|_flysystem|download)\//i.test(u.pathname))
      return "https://"+host+u.pathname;
  }
  return null;
}

export function citation(id,title,authors,date,url,locations,authorCount) {
  const name = clean(title,500);
  check(name && Array.isArray(authors));
  return {id,title:name,authors:authors.slice(0,12).map(x=>clean(x,150)).filter(Boolean),
    authorCount,date:clean(date,30)||null,url,resolver:resolver(locations)};
}
function alexRecord(hit,source,host) {
  const id = typeof hit?.id==="string" && hit.id.match(/^https:\/\/openalex\.org\/(W[1-9][0-9]{0,19})$/)?.[1];
  check(id && Array.isArray(hit.locations) && Array.isArray(hit.authorships??[]));
  const locations = hit.locations.filter(l=>l?.source?.id==="https://openalex.org/"+source && l.source.type==="repository");
  check(locations.length);
  const urls = locations.map(l=>l.landing_page_url);
  const record = citation(id, hit.display_name, (hit.authorships??[]).map(a=>a?.author?.display_name),
    hit.publication_date,hit.id,urls,hit.authorships?.length??null);
  return host ? {...record,repositoryUrl:landing(urls,host)} : record;
}
function aireRecord(hit,source) {
  check(typeof hit?.id==="string" && KEY.test(hit.id) && Array.isArray(hit.instances) && Array.isArray(hit.authors??[]));
  const locations = hit.instances.filter(i=>i?.hostedBy?.key===source);
  check(locations.length);
  return citation(hit.id,hit.mainTitle,(hit.authors??[]).map(a=>a?.fullName),hit.publicationDate,
    AIRE+"/"+hit.id,locations.flatMap(l=>Array.isArray(l.urls)?l.urls:[]),hit.authors?.length??null);
}

export async function indexed({route,id:source,host},args,read,page) {
  const alex = route==="OpenAlex";
  check(typeof source==="string" && (alex ? sourceID.test(source) : route==="OpenAIRE" && KEY.test(source)), "invalid");
  check(args && typeof args==="object" && !Array.isArray(args),"invalid");
  const {query,limit,id}=args;
  const endpoint=alex?ALEX:AIRE;
  const parse=hit=>alex?alexRecord(hit,source,host):aireRecord(hit,source);
  const fields=alex?"id,display_name,publication_date,authorships,locations":"id,mainTitle,publicationDate,authors.fullName,instances";
  if (id!==undefined) {
    check(Object.keys(args).length===1 && typeof id==="string" && (alex?workID:KEY).test(id),"invalid");
    const response = await read(endpoint+"/"+id+(alex?"?select="+fields:""));
    const hit = parse(response);
    check(hit.id===id);
    return [hit];
  }
  check(Object.keys(args).every(k=>["query","limit"].includes(k)) &&
    Number.isSafeInteger(limit) && limit>=1 && limit<=3 && typeof query==="string" &&
    query.length<=120 && /[\p{L}\p{N}]/u.test(query) && !/[\p{Cc}\p{Cf}]/u.test(query) && !privateText(query),"invalid");
  const options = alex ? {filter:"locations.source.id:"+source,per_page:limit}
                       : {filter:"instances.hostedBy.key:"+source,page_size:limit};
  const response=await read(endpoint+"?"+new URLSearchParams({...options,search:query,select:fields}));
  return verifiedPage(response?.results,limit,parse,page);
}
