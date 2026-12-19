import {test} from "node:test";
import assert from "node:assert/strict";
import worker from "./bundle.mjs";
test("registry production bundle: reject invalid inputs, recover exact typed public ID, keep fixtures excluded",async t=>{
 const writes=[]; const env={QA_TOKEN:"fixture",DB:{prepare(sql){return{bind(...params){return{sql,params,run:async()=>{},all:async()=>({results:[]})}}}},batch:async rows=>writes.push(...rows)}};
 let requests=[];t.mock.method(globalThis,"fetch",async url=>{requests.push(url);return Response.json({data:{id:"abc12",type:"nodes",attributes:{public:true,title:"Public fixture"}}});});
 async function rpc(method,params={},id=1){
  const jobs=[];const r=await worker.fetch(new Request("https://example.org/mcp/registry",{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer fixture"},body:JSON.stringify({jsonrpc:"2.0",id,method,params})}),env,{waitUntil:p=>jobs.push(p)}); await Promise.all(jobs); assert.equal(r.status,200);const body=await r.json();assert.equal(body.id,id);return body;
 }
 assert.ok((await rpc("initialize",{protocolVersion:"2025-11-25"})).result);
 assert.equal((await rpc("tools/list")).result.tools.length,5);
 assert.match((await rpc("tools/call",{name:"osf_fetch",arguments:{kind:"project"}})).error.message,/kind and identifier/);
 assert.match((await rpc("tools/call",{name:"osf_search",arguments:{query:"public"}})).error.message,/kind/);
 assert.equal((await rpc("tools/call",{name:"not_a_tool",arguments:{}})).error.code,-32602);
 assert.equal((await rpc("not_a_method")).error.code,-32601);
 assert.equal(requests.length,0);
 const valid=await rpc("tools/call",{name:"osf_fetch",arguments:{kind:"project",identifier:"https://api.osf.io/v2/nodes/abc12/"}});
 assert.equal(valid.result.isError,false);assert.equal(valid.result.structuredContent.id,"abc12");
 assert.deepEqual(requests,["https://api.osf.io/v2/nodes/abc12/"]);
 assert.ok(writes.filter(x=>x.sql.includes("INSERT INTO daily")).length>0);
 for(const row of writes.filter(x=>x.sql.includes("INSERT INTO daily")))assert.deepEqual(row.params.slice(-4),[0,0,1,0]);
 assert.ok(!JSON.stringify(writes).includes("abc12"));
});
