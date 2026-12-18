import assert from "node:assert/strict";
import {test} from "node:test";
import app from "./bundle.mjs";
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
test("production bundle retains rate ceiling and records excluded rate limits",async()=>{
 let last;for(let i=0;i<20;i++){writes.length=0;last=await search({query:"fixture"});if(last.status===429)break;}
 assert.equal(last.status,429);assert.deepEqual(writes.find(x=>x.sql.includes("error_daily")).params.slice(3),["osf_search","qa","http_rate_limit",0,429]);
});
