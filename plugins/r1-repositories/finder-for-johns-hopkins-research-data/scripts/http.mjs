// One sequential, bounded request. No user-selected hosts, redirects, credentials or retries.
const allowed = new Map([
  ["OpenAlex",["https://api.openalex.org","/works"]],
  ["OpenAIRE",["https://api.openaire.eu","/graph/v4/research-products"]],
  ["DataCite",["https://api.datacite.org","/dois"]],
  ["Dataverse",["https://dataverse.lib.virginia.edu","/api/"]]
]);
const maximum=4*1024*1024;

async function readBody(response) {
  const reader=response.body?.getReader();
  if (!reader) throw Error("schema");
  const parts=[];
  let size=0;
  try {
    while (true) {
      const {done,value}=await reader.read();
      if (done) break;
      size+=value.length;
      if (size>maximum) throw Error("size");
      parts.push(value);
    }
    return JSON.parse(Buffer.concat(parts).toString("utf8"));
  } catch(e) {
    await reader.cancel().catch(()=>{});
    throw Error(e.message==="size"?"size":"schema");
  }
}

export function transport(get=fetch) {
  const waitUntil=new Map();
  return async (route,link)=>{
    const [origin,path]=allowed.get(route)??[];
    const url=new URL(link);
    if (!origin || url.origin!==origin || url.username || url.password || url.hash ||
        !(url.pathname===path || url.pathname.startsWith(path.replace(/\/$/,"")+"/"))) throw Error("invalid");
    const now=Date.now();
    const delay=(waitUntil.get(origin)??0)-now;
    if (delay>1200) throw Error("busy");
    if (delay>0) await new Promise(done=>setTimeout(done,delay));
    waitUntil.set(origin,Date.now()+1100);
    let r;
    try {
      r=await get(url.href,{method:"GET",credentials:"omit",redirect:"manual",signal:AbortSignal.timeout(18000),
        headers:{Accept:"application/json","User-Agent":"OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)"}});
    } catch { throw Error("network"); }
    const tooLarge=Number(r.headers.get("content-length"))>maximum;
    const json=/^application\/(?:[\w.+-]+\+)?json(?:\s*;|$)/i.test(r.headers.get("content-type")||"");
    if(r.status!==200 || tooLarge || !json) await r.body?.cancel().catch(()=>{});
    if (r.status===429 || r.status===503) {
      const retry=r.headers.get("retry-after");
      const until=retry && /^\d+$/.test(retry)?Date.now()+Number(retry)*1000:Date.parse(retry)||0;
      waitUntil.set(origin,Math.max(Date.now()+3600000,until));
      throw Error("busy");
    }
    if (r.status>=300 && r.status<400) throw Error("redirect");
    if (r.status!==200) throw Error([401,403,404,410].includes(r.status)?"unavailable":"network");
    if (tooLarge) throw Error("size");
    if (!json) throw Error("schema");
    return readBody(r);
  };
}
