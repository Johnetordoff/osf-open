// Bundled inside the public Pages worker. The only request fields are public record IDs.
async function reviewRoute(request, limiter, record) {
  const url=new URL(request.url), path=url.pathname;
  const common={"Cache-Control":"no-store","Referrer-Policy":"no-referrer","X-Content-Type-Options":"nosniff",
    "Content-Security-Policy":"default-src 'none'; img-src 'self' data:; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"};
  const json=(obj,status=200,extra={})=>Response.json(obj,{status,headers:{...common,...extra}});
  const invalid=()=>json({error:'Check the public identifiers.'},400);
  if (url.search) return invalid();
  if(request.method==='GET' && Object.hasOwn(reviewAssets,path)) {
    const [type,body]=reviewAssets[path];
    return new Response(type==='image/png'?Uint8Array.from(atob(body),c=>c.charCodeAt(0)):body,
      {headers:{...common,"Content-Type":type}});
  }
  if (path!=='/review/public') return new Response(null,{status:404,headers:common});
  if (request.method!=='POST') return new Response(null,{status:405,headers:{...common,Allow:'POST'}});
  if (request.headers.has('origin') && request.headers.get('origin')!==url.origin) return json({},403);
  if (request.headers.get('content-type')?.split(';')[0] !== 'application/json') return json({},415);
  let input;
  try { input=JSON.parse(await readBounded(request.body,1024)); } catch { return invalid(); }
  if (!validObject(input)) return invalid();
  const {registration,preprint,ref}=input;
  const finder=Object.keys(input).length===1 && typeof ref==='string';
  if (finder) {
    try { finderRoute(ref); } catch { return invalid(); }
  } else if (Object.keys(input).length!==2 || typeof registration!=='string' || typeof preprint!=='string'
      || !/^[a-z0-9]{5,12}$/.test(registration) || !/^[a-z0-9]{5,12}_v[1-9]\d{0,5}$/.test(preprint)) return invalid();
  const cap=await limiter.limit();
  if (!cap.success) return json({error:'Pause and retry later.'},429,{'Retry-After':String(cap.retryAfter)});
  const start=Date.now();
  const finish=async (value,status,delay)=>{
    const elapsed=Date.now()-start;
    const quality={operation:finder?'review_finder':'review_pair',
      outcome:status===200?'success':status===429?'rate_limited':'unavailable',
      latency:elapsed<250?'lt250ms':elapsed<1000?'250-999ms':elapsed<5000?'1-4.99s':'5s_plus'};
    try {await record(status===200,quality);} catch {}
    return json(value,status,delay?{'Retry-After':String(delay)}:{});
  };
  try {
    if (finder) return finish(await lookupFinder(ref),200);
    const reg=await execute('osf_fetch',{kind:'registration',identifier:registration},false);
    const paper=await execute('osf_fetch',{kind:'preprint',identifier:preprint},false);
    if (reg.id!==registration || paper.id!==preprint) throw Error();
    const pair=compareRecords(reg,paper);
    const ok=pair.link_status==='explicit';
    return finish({pair,reg:ok?reg:pair.registration,paper:ok?paper:pair.preprint},200);
  } catch(e) {
    const busy=e?.status===429 || e?.retryAfter!=null;
    return finish({error:'Public metadata unavailable.'},busy?429:502,busy?e.retryAfter||60:0);
  }
}
