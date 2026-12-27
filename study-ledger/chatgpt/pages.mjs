import {bundleReview} from "../review/bundle.mjs";
// Package a Cloudflare Pages advanced-mode entry point, with no private Site metadata.
// Run the Python Worker builder first. Only the public worker bundle and a static fallback are copied.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const src = await readFile(dist + "server/index.js","utf8");
const gate = await readFile(new URL("./provider-gate.mjs",import.meta.url),"utf8");
const worker = await bundleReview() + "\n" + gate.replace(/^export /gm,"") + "\n" + src.replace("export default {", "const handler = {") + `
// Shared per runtime instance. No user keys or IPs.
let ends = 0, reads = 0;
const limiter = { async limit() {
  const now = Date.now();
  if (now >= ends) { ends = now + 60000; reads = 0; }
  if (reads >= 15) return {success:false, retryAfter: Math.ceil((ends - now) / 1000)};
  ++reads;
  return {success:true};
}};
const routeLabels = new Set(["chatgpt","chatgpt-live","claude","claude-duet","claude-code","claude-desktop","codex","gemini-cli","deepseek","copilot","cursor","vscode","registry","antigravity","unattributed"]);
export default {
  fetch(request, env, ctx) {
    const u = new URL(request.url);
    let client = "unattributed";
    if (u.pathname.startsWith("/mcp/")) {
      const label = u.pathname.slice(5);
      if (!routeLabels.has(label)) return new Response(null,{status:404});
      client = label;
      u.pathname = "/mcp";
      request = new Request(u,request);
    }
    const record = async (success,quality) => {
      if (!env?.ANALYTICS_DB) return;
      const qa = u.hostname.endsWith(".study-ledger-research.pages.dev") || !!env.ANALYTICS_QA_TOKEN && request.headers.get("x-osf-analytics-qa") === env.ANALYTICS_QA_TOKEN;
      const bot = /\\b(?:googlebot|bingbot|duckduckbot|yandexbot|baiduspider|uptimerobot|healthcheck)\\b/i.test(request.headers.get("user-agent") || "");
      const day = new Date().toISOString().slice(0,10);
      const usage = env.ANALYTICS_DB.prepare("INSERT INTO daily(day,domain,client,kind,attempts,successes,qa,known_bots) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(day,domain,client,kind) DO UPDATE SET attempts=attempts+excluded.attempts,successes=successes+excluded.successes,qa=qa+excluded.qa,known_bots=known_bots+excluded.known_bots").bind(day,"study-ledger-research.pages.dev",client,"tool_call",qa||bot?0:1,qa||bot||!success?0:1,qa?1:0,bot?1:0).run().catch(()=>{});
      const operation=(validQuality(quality)||["review_finder","review_pair"].includes(quality?.operation))?env.ANALYTICS_DB.prepare("INSERT INTO quality_daily(day,domain,client,operation,outcome,latency,traffic,events) VALUES(?,?,?,?,?,?,?,1) ON CONFLICT(day,domain,client,operation,outcome,latency,traffic) DO UPDATE SET events=events+1").bind(day,"study-ledger-research.pages.dev",client,quality.operation,quality.outcome,quality.latency,qa?"qa":bot?"crawler":"normal").run().catch(()=>{}):Promise.resolve();
      const receipt=Promise.all([usage,operation]);
      if(ctx?.waitUntil) ctx.waitUntil(receipt); else await receipt;
    };
    if(u.pathname==="/review" || u.pathname.startsWith("/review/"))
      return reviewRoute(request,limiter,record);
    return handler.fetch(request, {PUBLIC_HOST:"1", LOOKUPS:limiter,
      OPENAI_CHALLENGE:env?.OPENAI_CHALLENGE, ANALYTICS:record, PROVIDER_GATE:providerGate(env?.ANALYTICS_DB)});
  }
};
`;
const mod = await import("data:text/javascript;base64,"+Buffer.from(worker).toString("base64"));
const url = "https://example.org/mcp";
const call = (method, params={}) => mod.default.fetch(new Request(url,{
  method:"POST", headers:{"content-type":"application/json"},
  body: JSON.stringify({jsonrpc:"2.0", id:1, method, params})
}));
assert.equal((await (await call("tools/list")).json()).result.tools.length,5);
// Exercise the guard offline using valid schema and a synthetic OSF response.
const original = globalThis.fetch;
const clock = Date.now;
let now = 123456789, reads = 0;
try {
  Date.now = () => now;
  globalThis.fetch = async () => { reads++; return Response.json({data:[]}); };
  const args = {name:"osf_search",arguments:{kind:"project",query:"test"}};
  assert.ok((await (await call("tools/call")).json()).error);
  for(let i=0;i<15;i++) assert.equal((await call("tools/call",args)).status,200);
  now += 31500;
  const busy = await call("tools/call",args);
  assert.equal(busy.status,429);
  assert.equal(busy.headers.get("retry-after"),"29");
  assert.equal(reads,15);
  now += 28500;
  assert.equal((await call("tools/call",args)).status,200);
  assert.equal(reads,16);
} finally { globalThis.fetch = original; Date.now = clock; }
assert.equal((await call("tools/list")).status,200);
// Analytics regression: old URL stays functional; named routes count only calls;
// QA and crawler traffic cannot inflate attempts; telemetry failure is fail-open.
const captured=[],qualityCaptured=[];
const db={prepare(sql){return {bind(...values){if(sql.includes("osf_provider_hold"))return {first:async()=>null,run:async()=>({success:true})};(sql.includes("quality_daily")?qualityCaptured:captured).push(values);return {run:async()=>({success:true})}}}}};
const testEnv={ANALYTICS_DB:db,ANALYTICS_QA_TOKEN:"test-secret"};
const invoke=(path,method,params={},headers={})=>mod.default.fetch(new Request("https://example.org"+path,{method:"POST",headers:{"content-type":"application/json",...headers},body:JSON.stringify({jsonrpc:"2.0",id:2,method,params})}),testEnv);
const savedFetch=globalThis.fetch;
try {
  globalThis.fetch=async()=>Response.json({data:[]});
  const args={name:"osf_search",arguments:{kind:"project",query:"test"}};
  await invoke("/mcp","tools/list"); assert.equal(captured.length,0);
  assert.equal((await invoke("/mcp","tools/call",args)).status,200);
  assert.equal((await invoke("/mcp/claude-code","tools/call",args,{"x-osf-analytics-qa":"test-secret"})).status,200);
  assert.equal((await invoke("/mcp/gemini-cli","tools/call",args,{"user-agent":"Googlebot"})).status,200);
  assert.equal((await invoke("/mcp/not-a-platform","tools/call",args)).status,404);
  assert.equal(qualityCaptured.length,3);assert.deepEqual(qualityCaptured.map(x=>x.slice(2,5)),[["unattributed","osf_search","success"],["claude-code","osf_search","success"],["gemini-cli","osf_search","success"]]);assert.deepEqual(qualityCaptured.map(x=>x.at(-1)),["normal","qa","crawler"]);
  assert.deepEqual(captured.map(x=>x.slice(1)),[
    ["study-ledger-research.pages.dev","unattributed","tool_call",1,1,0,0],
    ["study-ledger-research.pages.dev","claude-code","tool_call",0,0,1,0],
    ["study-ledger-research.pages.dev","gemini-cli","tool_call",0,0,0,1]
  ]);
  testEnv.ANALYTICS_DB={prepare(){throw Error("offline")}};
  assert.equal((await invoke("/mcp/codex","tools/call",args)).status,200);
} finally {globalThis.fetch=savedFetch;}
// The production Pages entry point shares a D1 hold with other isolates.
const clockHold=Date.now,fetchHold=globalThis.fetch;
let holdNow=clockHold(),heldRow=null,providerCalls=0;
const sharedDB={prepare(sql){return {bind(...params){
  if(!sql.includes("osf_provider_hold"))return {run:async()=>({success:true})};
  return {first:async()=>heldRow&&heldRow.until_ms>params[0]?heldRow:null,
    run:async()=>{if(!heldRow||params[0]>heldRow.until_ms)heldRow={until_ms:params[0],status:params[1],source:params[2]};}};
}}}};
const modOther=await import("data:text/javascript;base64,"+Buffer.from(worker).toString("base64")+"#hold-confirmation");
const lookup=(m,path)=>m.default.fetch(new Request("https://example.org"+path,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:7,method:"tools/call",params:{name:"osf_fetch",arguments:{kind:"project",identifier:"4827u"}}})}),{ANALYTICS_DB:sharedDB});
try {
  Date.now=()=>holdNow;
  globalThis.fetch=async()=>++providerCalls===1
    ?new Response("private provider response",{status:503,headers:{"Retry-After":"120"}})
    :Response.json({data:{id:"4827u",type:"nodes",attributes:{public:true,title:"Public fixture"}}});
  const first=await lookup(mod,"/mcp/codex");assert.equal(first.status,200);
  assert.equal(first.headers.get("retry-after"),"120");
  assert.equal((await first.json()).result._meta.upstreamStatus,503);
  holdNow+=30000;
  const later=await lookup(modOther,"/mcp/chatgpt");assert.equal(later.headers.get("retry-after"),"90");
  const deferred=(await later.json()).result;assert.equal(deferred.isError,true);assert.equal(deferred._meta.providerCooldown,true);
  assert.equal(providerCalls,1);
  holdNow+=90000;
  const recovered=await lookup(modOther,"/mcp/chatgpt");assert.equal((await recovered.json()).result.structuredContent.id,"4827u");
  assert.equal(providerCalls,2);
} finally { Date.now=clockHold;globalThis.fetch=fetchHold; }
const html = await (await mod.default.fetch(new Request("https://example.org/"))).text();
assert.ok(html.includes("Study Ledger"));
await mkdir(dist+"pages",{recursive:true});
await writeFile(dist+"pages/_worker.js",worker);
await writeFile(dist+"pages/index.html",html);
console.log("Pages bundle verified, including shared request limit.");


