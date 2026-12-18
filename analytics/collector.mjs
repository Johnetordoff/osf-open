const OSF = "openscholarshipframework.org";
const UPSTREAM = "https://study-ledger-research.pages.dev/mcp";
export const clients = ["chatgpt","chatgpt-live","claude","claude-duet","claude-code","codex","gemini-cli","deepseek","copilot","cursor","vscode","registry","antigravity","claude-desktop","unattributed"];
export const domains = [OSF,"study-ledger-research.pages.dev","vhsark.com","johntordoff.com","osf.openscholarshipframework.org","git.openscholarshipframework.org","zenodo.openscholarshipframework.org","api.openscholarshipframework.org"];
const kinds = ["tool_call","page_view","download","referral"];
const base = {"cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer"};
const json = (value,status=200) => Response.json(value,{status,headers:base});
const now = () => new Date().toISOString().slice(0,10);
function validToken(a,b) {
  if (!a || !b || a.length!==b.length) return false;
  let v=0; for(let i=0;i<a.length;i++) v|=a.charCodeAt(i)^b.charCodeAt(i); return v===0;
}
function auth(req,key) {return validToken(req.headers.get("authorization"),"Bearer "+key) && Boolean(key);}
async function body(req,limit=65536) {
  if (+req.headers.get("content-length")>limit) throw Error("too large");
  const parts=[];let n=0;
  const rd=req.body?.getReader(); if(!rd) throw Error("missing");
  while(true){const {done,value}=await rd.read();if(done)break;n+=value.length;if(n>limit){await rd.cancel();throw Error("too large");}parts.push(value);}
  const bytes=new Uint8Array(n);let i=0;for(const p of parts){bytes.set(p,i);i+=p.length;}
  return JSON.parse(new TextDecoder().decode(bytes));
}
async function digest(id,domain,client,env) {
  if (!env.INSTALL_SALT || typeof id!=="string" || !/^[a-f0-9]{32}$/i.test(id)) return null;
  const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(env.INSTALL_SALT),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
  const data=new TextEncoder().encode(now().slice(0,7)+"|"+domain+"|"+client+"|"+id.toLowerCase());
  const signed=await crypto.subtle.sign("HMAC",key,data);
  return [...new Uint8Array(signed)].map(x=>x.toString(16).padStart(2,"0")).join("");
}
async function record(env,{domain,client,kind,success,qa=false,bot=false,install=null}) {
  if (!domains.includes(domain)||!clients.includes(client)&&client!=="website"&&client!=="chatgpt-editor"&&client!=="chatgpt-editor-beta"||!kinds.includes(kind)) throw Error("invalid dimension");
  const day=now();
  const statements=[env.DB.prepare("INSERT INTO daily(day,domain,client,kind,attempts,successes,qa,known_bots) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(day,domain,client,kind) DO UPDATE SET attempts=attempts+excluded.attempts,successes=successes+excluded.successes,qa=qa+excluded.qa,known_bots=known_bots+excluded.known_bots").bind(day,domain,client,kind,qa||bot?0:1,qa||bot||!success?0:1,qa?1:0,bot?1:0)];
  // Explicit opt-in only. Monthly rotation avoids indefinite cross-period identity.
  if(!qa&&!bot&&success&&kind==="tool_call"&&install){
    const h=await digest(install,domain,client,env);
    if(h) statements.push(env.DB.prepare("INSERT INTO installations(day,domain,client,digest,calls) VALUES(?,?,?,?,1) ON CONFLICT(day,domain,client,digest) DO UPDATE SET calls=calls+1").bind(day,domain,client,h));
  }
  await env.DB.batch(statements);
}
async function stats(env,days) {
  const from=new Date(Date.now()-(days-1)*86400000).toISOString().slice(0,10);
  const month=now().slice(0,7)+"-01";const since=from>month?from:month;
  const [daily,active]=await Promise.all([
    env.DB.prepare("SELECT day,domain,client,kind,attempts,successes,qa,known_bots FROM daily WHERE day>=? ORDER BY day,domain,client,kind").bind(from).all(),
    env.DB.prepare("SELECT domain,client,COUNT(*) AS active_installations,SUM(CASE WHEN days>1 THEN 1 ELSE 0 END) AS repeat_installations FROM (SELECT domain,client,digest,COUNT(DISTINCT day) AS days FROM installations WHERE day>=? GROUP BY domain,client,digest) GROUP BY domain,client").bind(since).all()
  ]);
  return {version:"1.0.0",window_days:days,from,to:now(),installation_window_from:since,daily:daily.results,active:active.results,coverage:"Since deployment; platform routes identify requested routing label, not verified provider identity. Installation estimates require explicit opt-in; unique people are not measured."};
}
const privacy="Study Ledger measurement gateway: anonymous counts of MCP tool attempts and successes by day and requested platform route. No query content, OSF records, IP address, user-agent string, account credentials, or raw installation identifiers are stored. If a client explicitly sends X-Analytics-Opt-In: 1 and a random 32-hex installation ID, a monthly HMAC pseudonym measures opt-in installations (not people), retained up to 35 days. Remove headers or use the original endpoint to opt out of installation measurement. Identified QA and known crawlers are excluded from adoption counts. Unidentified automation may remain. Cloudflare and OSF process network data separately.";
const bots=/\b(?:googlebot|bingbot|duckduckbot|yandexbot|baiduspider|uptimerobot|healthcheck)\b/i;
export function makeHandler(upstream=fetch) {return {
  async fetch(req,env,ctx={waitUntil:p=>p.catch(()=>{})}) {
    const u=new URL(req.url),p=u.pathname;
    if(p==="/health"&&req.method==="GET") return json({ok:true,version:"1.0.0"});
    if(p==="/privacy"&&req.method==="GET") return new Response(privacy,{headers:{...base,"content-type":"text/plain; charset=utf-8"}});
    if(p==="/stats"&&req.method==="GET") {
      if(!auth(req,env.READ_TOKEN)) return json({error:"Unauthorized"},401);
      const days=Number(u.searchParams.get("days")||30);if(![7,30,90].includes(days))return json({error:"Choose 7, 30 or 90 days"},400);
      try{return json(await stats(env,days));}catch{return json({error:"Analytics temporarily unavailable"},503);}
    }
    if(p==="/record"&&req.method==="POST") {
      if(!auth(req,env.INGEST_TOKEN)) return json({error:"Unauthorized"},401);
      let x;try{x=await body(req,2048);if(!x||typeof x.success!=="boolean"||x.qa!==undefined&&typeof x.qa!=="boolean")throw Error();
        await record(env,{domain:x.domain,client:x.client,kind:x.kind,success:x.success,qa:x.qa===true,bot:x.bot===true,install:x.optIn===true?x.installation:null});
        return json({ok:true},202);
      }catch{return json({error:"Invalid or unavailable record"},400);}
    }
    if(!p.startsWith("/mcp/")||!clients.includes(p.slice(5)))return json({error:"Not found"},404);
    if(req.method!=="POST")return new Response(null,{status:405,headers:{...base,allow:"POST"}});
    if(req.headers.get("origin")&&req.headers.get("origin")!==u.origin)return json({error:"Origin not allowed"},403);
    if(req.headers.get("content-type")?.split(";")[0].trim().toLowerCase()!=="application/json")return json({error:"Expected JSON"},415);
    let msg;try{msg=await body(req);}catch{return json({error:"Invalid or oversized JSON"},400);}
    if(!msg||Array.isArray(msg)||typeof msg!=="object")return json({error:"Invalid message"},400);
    const client=p.slice(5), actual=msg?.method==="tools/call"&&msg.jsonrpc==="2.0"&&Object.hasOwn(msg,"id");
    const qa=auth(req,env.QA_TOKEN),bot=bots.test(req.headers.get("user-agent")||"");
    let response;try{response=await upstream(UPSTREAM,{method:"POST",headers:{"content-type":"application/json","accept":"application/json, text/event-stream"},body:JSON.stringify(msg),redirect:"error"});}
    catch{return json({error:"Study Ledger upstream unavailable"},503);}
    if(actual){
      let success=false;try{const result=await response.clone().json();success=response.ok&&!!result.result&&!result.result.isError&&!result.error;}catch{}
      // A telemetry write must never block the research result.
      ctx.waitUntil(record(env,{domain:OSF,client,kind:"tool_call",success,qa,bot,install:req.headers.get("x-analytics-opt-in")==="1"?req.headers.get("x-analytics-installation"):null}).catch(()=>{}));
    }
    const headers=new Headers(base);for(const k of ["content-type","retry-after","mcp-session-id","mcp-protocol-version"])if(response.headers.has(k))headers.set(k,response.headers.get(k));
    return new Response(response.body,{status:response.status,headers});
  },
  async scheduled(_,env,ctx){const cutoff=new Date(Date.now()-35*86400000).toISOString().slice(0,10);ctx.waitUntil(env.DB.prepare("DELETE FROM installations WHERE day<?").bind(cutoff).run());}
};}
export default makeHandler();
