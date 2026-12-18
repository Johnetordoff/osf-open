import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeHandler} from './collector.mjs';
let writes=[];
const env={READ_TOKEN:'read',INGEST_TOKEN:'write',QA_TOKEN:'qa',INSTALL_SALT:'salt',DB:{prepare(sql){return {bind(...params){return {sql,params,all:async()=>({results:[]}),run:async()=>({})}}}},async batch(v){writes.push(...v)}}};
const mock=async(_,options)=>Response.json({jsonrpc:'2.0',id:JSON.parse(options.body).id,result:{isError:false,content:[]}});
const app=makeHandler(mock);const base='https://example.com';
const rpc=(method,path='/mcp/claude',headers={})=>new Request(base+path,{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params:{name:'osf_search',arguments:{query:'never stored'}}})});
async function hit(req){const p=[];const r=await app.fetch(req,env,{waitUntil:x=>p.push(x)});await Promise.all(p);return r;}
test('authenticated stats only',async()=>{assert.equal((await hit(new Request(base+'/stats'))).status,401);assert.equal((await hit(new Request(base+'/stats',{headers:{authorization:'Bearer read'}}))).status,200)});
test('protocol discovery is not adoption',async()=>{writes=[];assert.equal((await hit(rpc('tools/list'))).status,200);assert.equal(writes.length,0)});
test('successful call counts no prompt or IDs',async()=>{writes=[];assert.equal((await hit(rpc('tools/call'))).status,200);assert.equal(writes.length,1);assert.deepEqual(writes[0].params.slice(1),['openscholarshipframework.org','claude','tool_call',1,1,0,0]);assert.ok(!JSON.stringify(writes).includes('never stored'))});
test('known QA isolated',async()=>{writes=[];await hit(rpc('tools/call','/mcp/claude',{authorization:'Bearer qa'}));assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0])});
test('unknown platform denied',async()=>assert.equal((await hit(rpc('tools/call','/mcp/other'))).status,404));
test('untrusted public recording denied',async()=>assert.equal((await hit(new Request(base+'/record',{method:'POST',body:'{}'}))).status,401));
test('explicit opt-in only, fingerprint is never stored',async()=>{writes=[];const id='a'.repeat(32);await hit(rpc('tools/call','/mcp/deepseek',{'x-analytics-opt-in':'1','x-analytics-installation':id}));assert.equal(writes.length,2);assert.match(writes[1].params[3],/^[a-f0-9]{64}$/);assert.ok(!JSON.stringify(writes).includes(id));});
test('known crawlers are excluded',async()=>{writes=[];await hit(rpc('tools/call','/mcp/claude',{'user-agent':'Googlebot'}));assert.deepEqual(writes[0].params.slice(-4),[0,0,0,1])});
test('upstream failure does not report a success',async()=>{writes=[];const failing=makeHandler(async()=>Response.json({jsonrpc:'2.0',id:1,result:{isError:true}}));const p=[];await failing.fetch(rpc('tools/call'),env,{waitUntil:x=>p.push(x)});await Promise.all(p);assert.deepEqual(writes[0].params.slice(-4),[1,0,0,0]);});

test('installation pseudonyms deduplicate within a platform, not across platforms, and require consent',async()=>{const a='a'.repeat(32),b='b'.repeat(32);const opts=id=>({'x-analytics-opt-in':'1','x-analytics-installation':id});const h=async(path,headers)=>{writes=[];await hit(rpc('tools/call',path,headers));return writes.length===2?writes[1].params[3]:null};const first=await h('/mcp/claude',opts(a));assert.ok(first);assert.equal(await h('/mcp/claude',opts(a)),first);assert.notEqual(await h('/mcp/claude',opts(b)),first);assert.notEqual(await h('/mcp/codex',opts(a)),first);assert.equal(await h('/mcp/claude',{'x-analytics-installation':a}),null);assert.equal(await h('/mcp/claude',{...opts(a),authorization:'Bearer qa'}),null);assert.equal(await h('/mcp/claude',{...opts(a),'user-agent':'Googlebot'}),null)});
