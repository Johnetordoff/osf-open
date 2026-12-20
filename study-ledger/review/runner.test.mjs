import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runBatch} from './runner.mjs';
import worker from '../chatgpt/worker.mjs';
import {readFile} from 'node:fs/promises';

const ids={registration:'abc12',preprint:'def34_v1'};
const reg={id:'abc12',registration_responses:{q12:'Primary outcome: Reading. Sample size: 120.'}};
const paper={id:'def34_v1',description:'Primary outcome: Speed. Sample size: 105.'};
const pair={registration:reg,preprint:paper,link_status:'explicit'};
const ok=async()=>({reg,paper,pair});
test('public versioned review labels evidence, uses manual overrides and never submits excerpts',async()=>{
 const [a,b]=await runBatch([{...ids,report:{primary:'Reading',source:'Manuscript p4'}},ids],{pairLookup:async args=>{assert.deepEqual(args,ids);return ok()}});
 assert.equal(a.comparisons[0].status,'match');
 assert.match(a.comparisons[0].reportSource,/p4/);
 assert.match(b.comparisons[0].planSource,/q12/); assert.match(b.comparisons[2].note,/-15/);
});
test('version, link and withdrawal gates precede analysis',async()=>{
 for (const response of [{...await ok(),pair:{...pair,link_status:'unconfirmed'}},{...await ok(),paper:{...paper,withdrawn:true}},{...await ok(),paper:{...paper,id:'def34_v2'}}]){
   const [row]=await runBatch([ids],{pairLookup:async()=>response}); assert.notEqual(row.status,'reviewed');assert.deepEqual(row.comparisons,[]);
 }
});
test('cache per run, isolate missing data, bound batch and reject signed links',async()=>{
 let calls=0;const [a,b,c,d,e]=await runBatch([ids,ids,{registration:'abc12?view_only=secret'}, {finders:['https://host.example/token']},{plan:{sample:120},report:{sample:105}}],{pairLookup:async()=>{calls++;return ok()}});
 assert.equal(calls,1);assert.equal(c.status,'error');assert.equal(d.status,'error');assert.equal(e.status,'reviewed');assert.deepEqual(a.comparisons,b.comparisons);
 await assert.rejects(runBatch(Array(51).fill(ids)));
});
test('throttling pauses uncached calls and local work continues',async()=>{
 let calls=0;
 const [a,b,c]=await runBatch([ids,{...ids,registration:'xy123'},{plan:{primary:'A'}}],{pairLookup:async()=>{calls++;throw Object.assign(Error(),{status:429})}});
 assert.equal(calls,1);assert.equal(a.status,'error');assert.equal(b.status,'error');assert.equal(c.status,'reviewed');
});
test('cross repository reference only, signal missing records',async()=>{
 const [r]=await runBatch([{finders:['doi:10.5281/zenodo.123','zenodo:234'],doi:'10.5281/zenodo.123'}],{finderLookup:async s=>{
   if(s==='zenodo:234') throw Error();
   return {title:'Record',doi:'10.5281/zenodo.123',source:'DataCite'};
 }});
 assert.deepEqual(r.finders.map(f=>f.status),['match','missing']);
});
test('MCP version and modern tool discovery track the Registry, with preserved legacy clients',async()=>{
 const rpc=async (method,params={},extras={})=>(await (await worker.fetch(new Request('https://example.org/mcp',{method:'POST',headers:{'content-type':'application/json',...extras},body:JSON.stringify({id:1,jsonrpc:'2.0',method,params})}))).json()).result;
 const get=async p=>JSON.parse(await readFile(new URL('../'+p,import.meta.url),'utf8'));
 const version=(await rpc('initialize')).serverInfo.version;
 for(const p of ['plugin.json','.claude-plugin/plugin.json','gemini-extension.json','server.json','releases/0.3.2/server.json'])assert.equal((await get(p)).version,version);
 const modern=await rpc('tools/list',{_meta:{'io.modelcontextprotocol/protocolVersion':'2026-07-28'}});
 assert.deepEqual([modern.resultType,modern.ttlMs,modern.cacheScope],['complete',0,'private']);
 assert.equal((await rpc('tools/list')).resultType,undefined);
 const call=await rpc('tools/call',{name:'osf_fetch',arguments:{kind:'project',identifier:'https://bad.invalid/'}},{'mcp-protocol-version':'2026-07-28'});
 assert.equal(call.resultType,'complete');assert.equal(call.isError,true);
});
test('hosted screening checks real structured records in the dispatcher and blocks unlinked pairs',async t=>{
 const data = [reg,paper,reg,paper];let count=0;
 t.mock.method(globalThis,'fetch',async()=>{ const item=data[count++];return Response.json({data:{type:item===reg?'registrations':'preprints',id:item.id,attributes:{...item,public:true,prereg_links:count===2?['https://osf.io/abc12/']:[]}}});});
 const read=async()=> (await (await worker.fetch(new Request('https://example.org/mcp',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:4,method:'tools/call',params:{name:'osf_compare',arguments:ids}})}))).json()).result.structuredContent;
 const result=await read();assert.equal(result.screening.length,4);assert.equal(result.screening[0].status,'different');assert.match(result.screening[2].note,/-15/);
 assert.equal((await read()).screening,undefined);
});
