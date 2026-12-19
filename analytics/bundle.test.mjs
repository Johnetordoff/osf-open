import assert from "node:assert/strict";
import {test} from "node:test";
import app from "./bundle.mjs";
// Keep the Registry recoveries in both existing exact-bundle CI jobs.
import "./registry-recovery.test.mjs";
import "./checks.test.mjs";
import "./framework.test.mjs";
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
