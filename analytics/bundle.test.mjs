import assert from "node:assert/strict";
import {test} from "node:test";
import app from "./bundle.mjs";
// Keep the Registry recoveries in both existing exact-bundle CI jobs.
import "./registry-recovery.test.mjs";
import "./checks.test.mjs";
import "./framework.test.mjs";
import "./failure-evidence.test.mjs";
import "./catalog-search.test.mjs";
import "./transport-discovery.test.mjs";
import "./probe-resilience.test.mjs";
import "../study-ledger/chatgpt/read-resilience.test.mjs";
const writes=[];
const env={QA_TOKEN:"test",DB:{prepare(sql){return {bind(...params){return {sql,params}}}},async batch(s){writes.push(...s)}}};
async function call(method,params,id=1,client="registry"){
 const pending=[];const res=await app.fetch(new Request("https://example.com/mcp/"+client,{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer test"},body:JSON.stringify({jsonrpc:"2.0",id,method,params})}),env,{waitUntil:p=>pending.push(p)});
 await Promise.all(pending);return {status:res.status,body:await res.json()};
}
const search=arguments_=>call("tools/call",{name:"osf_search",arguments:arguments_});
test("production bundle discovery and failure/recovery use local dispatcher, not a mock proxy",async t=>{
 const d=await call("tools/list",{});assert.ok(d.body.result.tools.find(x=>x.name==="osf_search"));
 t.mock.method(globalThis,"fetch",async(url)=>{assert.match(url,/^https:\/\/api\.osf\.io\/v2\//);return Response.json({data:[],links:{next:null},meta:{total:0}})});
 for(const [args,reason] of [[{query:"fixture"},"missing_kind"],[{kind:"project",query:"fixture",limit:"1"},"invalid_limit"]]){
   writes.length=0;const r=await search(args);assert.equal(r.status,200);assert.equal(r.body.error.code,-32602);assert.equal(r.body.error.data.reason,reason);
   assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["osf_search","qa",reason,-32602,200]);
 }
 writes.length=0;const good=await search({kind:"project",query:"fixture",limit:1});assert.equal(good.body.result.isError,false);assert.equal(writes.some(x=>x.sql.includes("error_daily")),false);
});
test("private title text never reaches OSF, the response or diagnostics", async t => {
  const send = t.mock.method(globalThis, "fetch", async () => Response.json({data: []}));
  writes.length = 0;
  const response = await search({kind:"project", query:"API-Key: synthetic-private-value"});
  assert.equal(response.body.result.isError, true);
  assert.equal(send.mock.callCount(), 0);
  assert.doesNotMatch(JSON.stringify([response, writes]), /synthetic-private-value/);
});
test("Codex unknown tool error is actionable without storing its name, then discovered fetch succeeds",async t=>{
 writes.length=0;
 const unknown=await call("tools/call",{name:"unknown-private-fixture",arguments:{}},1,"codex");
 assert.equal(unknown.body.error.code,-32602);assert.equal(unknown.body.error.data.reason,"unknown_tool");assert.match(unknown.body.error.message,/tools\/list/);
 assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["other","qa","unknown_tool",-32602,200]);
 assert.ok(!JSON.stringify(writes).includes("unknown-private-fixture"));
 const d=await call("tools/list",{},2,"codex");assert.ok(d.body.result.tools.some(x=>x.name==="osf_fetch"));
 t.mock.method(globalThis,"fetch",async()=>Response.json({data:{id:"h79ws",type:"registrations",attributes:{public:true,title:"fixture"}}}));
 const good=await call("tools/call",{name:"osf_fetch",arguments:{kind:"registration",identifier:"h79ws"}},3,"codex");assert.equal(good.body.result.isError,false);
});
test("ChatGPT Live gateway invalid identifier emits a fixed reason and never fetches OSF",async t=>{
 t.mock.method(globalThis,"fetch",async()=>{throw Error("network should not be reached")});
 writes.length=0;const r=await call("tools/call",{name:"osf_fetch",arguments:{kind:"registration",identifier:"bad/private/path"}},1,"chatgpt-live");
 assert.equal(r.body.result.isError,true);assert.equal(r.body.result._meta.diagnosticReason,"invalid_identifier");
 assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["osf_fetch","qa","invalid_identifier",0,200]);
 assert.ok(!JSON.stringify(writes).includes("bad/private/path"));
});
test("production bundle records malformed JSON, rejected method, and registry unknown tool separately",async()=>{
 writes.length=0;
 const pending=[];
 const invalid=await app.fetch(new Request("https://example.com/mcp/registry",{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer test"},body:"{private"}),env,{waitUntil:p=>pending.push(p)});
 await Promise.all(pending);assert.equal(invalid.status,400);assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["other","qa","invalid_json",-32700,400]);
 assert.deepEqual(await invalid.json(),{error:"Invalid JSON"});
 assert.equal(writes.some(x=>x.sql.includes("quality_daily")||x.params.includes("tool_call")),false);
 assert.ok(!JSON.stringify(writes).includes("{private"));
 writes.length=0;
 const corrected=await call("tools/list",{});
 assert.equal(corrected.status,200);
 assert.deepEqual(corrected.body.result.tools.map(t=>t.name).sort(),
   ["osf_compare","osf_contributors","osf_fetch","osf_files","osf_search"]);
 assert.equal(writes.some(x=>x.sql.includes("error_daily")||x.params.includes("tool_call")),false);
 writes.length=0;const missing=await call("fixture/unknown",{});assert.equal(missing.body.error.code,-32601);assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["other","qa","unknown_method",-32601,200]);
 writes.length=0;const unknown=await call("tools/call",{name:"private-fixture",arguments:{}});assert.equal(unknown.body.error.data.reason,"unknown_tool");assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["other","qa","unknown_tool",-32602,200]);
});
test("invalid arguments never crowd out valid lookups, while call 16 still gets a 429", async t => {
  const { default: gateway } = await import("./bundle.mjs?quota-test");
  let reads = 0;
  t.mock.method(globalThis, "fetch", async () => {
    reads++;
    return Response.json({data: [], links: {next: null}});
  });
  async function attempt(id, args) {
    writes.length = 0;
    const pending = [];
    const req = new Request("https://example.com/mcp/registry", {
      method: "POST", headers: {"content-type":"application/json", authorization:"Bearer test"},
      body: JSON.stringify({jsonrpc:"2.0", id, method:"tools/call", params:{name:"osf_search", arguments:args}}),
    });
    const res = await gateway.fetch(req, env, {waitUntil: p => pending.push(p)});
    await Promise.all(pending);
    return res;
  }
  for (let i = 0; i < 16; i++) {
    const rejected = await attempt(i, {query:"fixture"});
    assert.equal((await rejected.json()).error.data.reason, "missing_kind");
  }
  assert.equal(reads, 0);
  const args = {kind:"project", query:"fixture"};
  for (let i = 16; i < 31; i++) {
    assert.equal((await (await attempt(i, args)).json()).result.isError, false);
  }
  const last = await attempt(31, args);
  assert.equal(last.status, 429);
  assert.ok(last.headers.get("retry-after"));
  assert.equal(reads, 15);
  assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["osf_search","qa","http_rate_limit",0,429]);
});

test("bundled OSF failures count once per tool request and the next lookup can recover", async t => {
  const {default: gateway} = await import("./bundle.mjs?attempt-accounting");
  const replies = [
    () => { throw new DOMException("private timeout", "TimeoutError"); },
    () => new Response("private malformed provider body"),
    () => new Response(new Uint8Array(4 * 1024 * 1024 + 1)),
    () => Response.json({data: [], links: {next: null}, meta: {total: 0}}),
  ];
  const requests = [];
  t.mock.method(globalThis, "fetch", async (url, options) => {
    requests.push({url, options});
    return replies.shift()();
  });
  for (const id of [1, 2, 3, 4]) {
    const success = id === 4;
    const pending = [];
    writes.length = 0;
    const request = new Request("https://example.com/mcp/registry", {
      method: "POST", headers: {"content-type": "application/json"},
      body: JSON.stringify({jsonrpc: "2.0", id, method: "tools/call", params: {
        name: "osf_search", arguments: {kind: "project", query: "fixture", limit: 1},
      }}),
    });
    const response = await gateway.fetch(request, env, {waitUntil: p => pending.push(p)});
    await Promise.all(pending);
    assert.equal(requests.length, id);
    const {url, options} = requests.at(-1);
    assert.equal(new URL(url).origin, "https://api.osf.io");
    assert.equal(new URL(url).searchParams.get("filter[title][icontains]"), "fixture");
    assert.ok(options.signal instanceof AbortSignal);
    const body = await response.json();
    assert.equal(response.status, 200);
    assert.equal(body.id, id);
    assert.equal(body.result.isError, !success);
    if (id === 3) assert.equal(body.result._meta.diagnosticReason, "response_too_large");
    const daily = writes.filter(x => x.sql.includes("INSERT INTO daily("));
    assert.equal(daily.length, 1);
    assert.deepEqual(daily[0].params.slice(2), ["registry", "tool_call", 1, Number(success), 0, 0]);
    const quality = writes.filter(x => x.sql.includes("INSERT INTO quality_daily("));
    assert.equal(quality.length, 1);
    assert.equal(quality[0].params[4], success ? "success" : "tool_error");
    assert.equal(writes.filter(x => x.sql.includes("INSERT INTO error_daily(")).length, success ? 0 : 1);
    assert.doesNotMatch(JSON.stringify([body, writes]), /private timeout|private malformed provider body/);
  }
});

test("Editor Beta public read diagnostics keep QA exclusions and never infer a cause", async () => {
  const site = { ...env, INGEST_TOKEN: "fixture-ingest" };
  const failed = {
    domain: "openscholarshipframework.org", client: "chatgpt-editor-beta",
    kind: "tool_call", success: false, qa: true,
    quality: {operation:"osf_fetch", outcome:"tool_error", latency:"lt250ms"}
  };
  const diagnostic = {reason:"invalid_identifier", code:0, status:200};
  async function send(data, authorized = true) {
    writes.length = 0;
    const response = await app.fetch(new Request("https://example.org/record", {
      method:"POST", headers: authorized ? {authorization:"Bearer fixture-ingest"} : {},
      body: JSON.stringify(data)
    }), site, {});
    assert.equal(response.status, authorized ? 202 : 401);
    assert.doesNotMatch(JSON.stringify(writes), /sensitive text/);
    return writes.filter(row => row.sql.includes("INSERT INTO error_daily")).map(row => row.params.slice(2));
  }
  assert.deepEqual(await send(failed, false), []);
  assert.equal(writes.length, 0);
  for (const [input, reason, http] of [
    [failed, "tool_error", 0], [{...failed, diagnostic}, "invalid_identifier", 200]
  ]) {
    assert.deepEqual(await send(input), [["chatgpt-editor-beta", "osf_fetch", "qa", reason, 0, http]]);
    assert.equal(writes.length, 4);
    assert.equal(writes.filter(w=>w.sql.includes("failure_hourly")).length, 1);
    assert.deepEqual(writes.find(row => row.sql.includes("INSERT INTO daily(")).params.slice(-4), [0,0,1,0]);
    assert.deepEqual(writes.find(row => row.sql.includes("INSERT INTO quality_daily")).params.slice(3),
      ["osf_fetch","tool_error","lt250ms","qa"]);
  }
  for (const change of [
    {diagnostic:{...diagnostic, reason:"sensitive text"}}, {diagnostic:{...diagnostic, raw:"sensitive text"}},
    {diagnostic:{...diagnostic, status:403}}, {diagnostic:null}, {client:"codex"},
    {quality:{...failed.quality, operation:"osf_edit_apply"}}, {kind:"protocol_request"},
    {success:true, quality:{...failed.quality, outcome:"success"}}
  ]) assert.deepEqual(await send({...failed, ...change}), []);
  assert.deepEqual(await send({...failed, qa:false, bot:true}),
    [["chatgpt-editor-beta","osf_fetch","crawler","tool_error",0,0]]);
  assert.deepEqual(await send({...failed, qa:false}),
    [["chatgpt-editor-beta","osf_fetch","normal","tool_error",0,0]]);
});

test("registry GET event stream refusal and POST discovery stay separate from tool use", async () => {
  const url = "https://example.org/mcp/registry";
  const pending = [];
  writes.length = 0;
  const get = await app.fetch(new Request(url, {
    headers: {accept:"text/event-stream", authorization:"Bearer test"}
  }), env, {waitUntil: p => pending.push(p)});
  await Promise.all(pending);
  assert.equal(get.status, 405);
  assert.equal(get.headers.get("allow"), "POST");
  assert.deepEqual(writes.find(w => w.sql.includes("INSERT INTO daily(")).params.slice(2),
    ["registry","protocol_request",0,0,1,0]);
  assert.deepEqual(writes.find(w => w.sql.includes("INSERT INTO error_daily")).params.slice(3),
    ["other","qa","sse_not_supported",0,405]);
  const init = await call("initialize", {protocolVersion:"2025-03-26",capabilities:{},clientInfo:{name:"fixture",version:"1"}});
  assert.equal(init.body.result.protocolVersion, "2025-03-26");
  assert.equal((await call("tools/list", {})).body.result.tools.length, 5);
  assert.equal(writes.some(w => w.sql.includes("quality_daily") || w.params.includes("tool_call")), false);
});

test("registry advertises empty optional inventories on legacy and modern protocols without adoption or provider reads", async t => {
  const reads = t.mock.method(globalThis, "fetch", async () => { throw Error("unexpected provider read"); });
  writes.length = 0;
  const init = await call("initialize", {protocolVersion:"2025-11-25", capabilities:{},
    clientInfo:{name:"fixture", version:"1"}});
  const modern = await call("server/discover", {});
  for (const caps of [init.body.result.capabilities,modern.body.result.capabilities]) {
    assert.ok(caps.tools);
    assert.deepEqual(caps.resources,{listChanged:false});
    assert.deepEqual(caps.prompts,{listChanged:false});
  }
  for (const [method,field] of [["resources/list","resources"],["resources/templates/list","resourceTemplates"],["prompts/list","prompts"]]) {
    const legacy = await call(method, {}, 2);
    assert.equal(legacy.status, 200);
    assert.equal(legacy.body.id, 2);
    assert.deepEqual(legacy.body.result,{[field]:[]});
    const latest=await call(method,{_meta:{"io.modelcontextprotocol/protocolVersion":"2026-07-28"}},3);
    assert.deepEqual(latest.body.result,{[field]:[],resultType:"complete"});
  }
  const tools = await call("tools/list",{},4);
  assert.deepEqual(tools.body.result.tools.map(x=>x.name).sort(),
    ["osf_compare","osf_contributors","osf_fetch","osf_files","osf_search"]);
  assert.equal(writes.length,0);
  for(const [method,params] of [["resources/read",{uri:"file:///synthetic-private"}],["prompts/get",{name:"synthetic-private"}]]){
    const denied=await call(method,params,5);
    assert.equal(denied.body.error.code,-32602);assert.doesNotMatch(JSON.stringify(denied),/synthetic-private/);
  }
  assert.equal(reads.mock.callCount(),0);
});

test("excluded recovery stops on the first 429, then verifies a corrected registration in a separate check",async t=>{
  const gateway = (await import("./bundle.mjs?single-attempt")).default;
  let calls = 0;
  t.mock.method(globalThis,"fetch",async()=>{
    if (++calls === 1) return new Response(null,{status:429,headers:{"Retry-After":"1"}});
    return Response.json({data:{id:"h79ws",type:"registrations",attributes:{public:true,title:"Synthetic"}}});
  });
  const read=async()=>{
    const pending=[];
    const req=new Request("https://example.org/mcp/codex",{method:"POST",headers:{
      "content-type":"application/json","user-agent":"OSF-regression-healthcheck/1.0"},
      body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"osf_fetch",
        arguments:{kind:"registration",identifier:"h79ws"}}})});
    const res=await gateway.fetch(req,env,{waitUntil:p=>pending.push(p)});
    await Promise.all(pending);
    assert.equal(res.status,200);
    return (await res.json()).result;
  };
  const first=await read();
  assert.equal(calls,1);
  assert.equal(first.isError,true);
  assert.equal(first._meta.diagnosticReason,"tool_rate_limit");
  assert.equal(first._meta.retryAfterSeconds,1);
  const held=await read();
  assert.equal(calls,1);
  assert.equal(held._meta.providerCooldown,true);
  assert.equal(held.isError,true);
  const realNow=Date.now;
  t.mock.method(Date,"now",()=>realNow()+1100);
  const next=await read();
  assert.equal(calls,2);
  assert.equal(next.isError,false);
  assert.equal(next.structuredContent.id,"h79ws");
  assert.equal(next.structuredContent.kind,"registration");
});


test("503 provider guidance is propagated, shared across routes, and never treated as recovery",async t=>{
  const gateway=(await import("./bundle.mjs?provider-unavailable")).default;
  const other=(await import("./bundle.mjs?provider-other-isolate")).default;
  let hold=null, calls=0, now=Date.now();
  t.mock.method(Date,"now",()=>now);
  const mockDB={...env.DB,prepare(sql){
    if(!sql.includes("osf_provider_hold"))return env.DB.prepare(sql);
    return {bind(...params){return {
      first:async()=>hold&&hold.until_ms>params[0]?hold:null,
      run:async()=>{if(!hold||params[0]>hold.until_ms)hold={until_ms:params[0],status:params[1],source:params[2]};}
    }}};
  }};
  t.mock.method(globalThis,"fetch",async()=>{
    if(++calls===1)return new Response("private provider detail",{status:503,headers:{"Retry-After":"120"}});
    return Response.json({data:{id:"4827u",type:"nodes",attributes:{public:true,title:"Public test project"}}});
  });
  async function invoke(worker,client){
    const pending=[];
    const res=await worker.fetch(new Request("https://example.org/mcp/"+client,{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer test"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"osf_fetch",arguments:{kind:"project",identifier:"4827u"}}})}),{...env,DB:mockDB},{waitUntil:p=>pending.push(p)});
    await Promise.all(pending);
    assert.equal(res.status,200);
    return {retry:res.headers.get("retry-after"),result:(await res.json()).result};
  }
  const first=await invoke(gateway,"codex");
  assert.equal(first.retry,"120");assert.equal(first.result.isError,true);
  assert.deepEqual(first.result._meta,{diagnosticReason:"upstream_http",upstreamStatus:503,retryAfterSeconds:120,retryAfterSource:"provider"});
  assert.doesNotMatch(JSON.stringify(first),/private provider detail/);
  assert.equal(writes.findLast(x=>x.sql.includes("error_daily")).params[5],"upstream_503");
  now+=30000;
  const held=await invoke(other,"chatgpt");
  assert.equal(held.retry,"90");assert.equal(held.result._meta.providerCooldown,true);
  assert.equal(held.result._meta.upstreamStatus,undefined);assert.equal(held.result.isError,true);assert.equal(calls,1);
  now+=90000;
  const recovered=await invoke(other,"chatgpt");
  assert.equal(recovered.result.isError,false);assert.equal(recovered.result.structuredContent.id,"4827u");assert.equal(calls,2);
});

test("deployed bundle forwards a Finder route to its hosted Site, not the in-process Study Ledger",async()=>{
  const original=globalThis.fetch;const seen=[];
  globalThis.fetch=async(url,options)=>{seen.push({url,body:JSON.parse(options.body)});return Response.json({jsonrpc:"2.0",id:7,result:{isError:false,content:[{type:"text",text:"ok"}]}});};
  try{
    writes.length=0;const pending=[];
    const res=await app.fetch(new Request("https://example.com/finder/finder-for-arxiv/mcp/claude-code",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:7,method:"tools/call",params:{name:"arxiv_search",arguments:{query:"x"}}})}),env,{waitUntil:x=>pending.push(x)});
    await Promise.all(pending);
    assert.equal(res.status,200);assert.deepEqual(seen.map(s=>s.url),["https://arxiv-finder.johnetordoff.chatgpt.site/api/mcp"]);
    assert.equal(seen[0].body.params.name,"arxiv_search");
    assert.ok(writes.some(w=>w.params[1]==="arxiv-finder.johnetordoff.chatgpt.site"&&w.params[2]==="claude-code"));
  }finally{globalThis.fetch=original;}
});
