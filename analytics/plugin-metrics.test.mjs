import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeHandler} from './collector.mjs';
import dashboard from './dashboard.mjs';
import {finderRoutes} from './finder-routes.mjs';

const pairs=Object.keys(finderRoutes);
const a=pairs.find(p=>pairs.some(q=>q!==p&&new URL(finderRoutes[q]).hostname===new URL(finderRoutes[p]).hostname));
const b=pairs.find(q=>q!==a&&new URL(finderRoutes[q]).hostname===new URL(finderRoutes[a]).hostname);
assert.ok(a&&b);
const base='https://example.test';
const app=makeHandler(async(_,opts)=>Response.json({jsonrpc:"2.0",id:JSON.parse(opts.body).id,result:{content:[]}}));
const path=p=>'/finder/'+p+'/mcp/claude-code';
const request=(url,headers={},method='tools/call')=>new Request(base+url,{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params:{name:"private-operation",arguments:{query:"private-query"}}})});
function db({unavailable=false}={}){
 const exact=[],legacy=[];
 const env={READ_TOKEN:'read',QA_TOKEN:'qa',INGEST_TOKEN:'write',DB:{prepare(sql){return {bind(...params){return {sql,params,run:async()=>{if(sql.includes('plugin_daily')){if(unavailable)throw Error('missing table');exact.push(params)}},all:async()=>{if(sql.includes('plugin_daily')&&unavailable)throw Error('missing table');return {results:[]}}}}}},batch:async s=>legacy.push(...s)}};
 return {env,exact,legacy};
}
async function hit(req,env,handler=app){const p=[];const r=await handler.fetch(req,env,{waitUntil:x=>p.push(x)});await Promise.all(p);return r;}
test('same-host plugin slugs remain separate, without request contents',async()=>{
 const {env,exact}=db();await hit(request(path(a)),env);await hit(request(path(b)),env);
 assert.equal(exact.length,2);assert.equal(exact[0][1],a);assert.equal(exact[1][1],b);
 assert.equal(exact[0][2],exact[1][2]);assert.deepEqual(exact[0].slice(3,7),['claude-code','tool_call','normal','success']);
 assert.doesNotMatch(JSON.stringify(exact),/private-query|private-operation/);
});
test('QA and crawler traffic have separate classes; discovery is excluded',async()=>{
 const {env,exact}=db();await hit(request(path(a),{authorization:'Bearer qa'}),env);
 await hit(request(path(a),{'user-agent':'Googlebot'}),env);
 await hit(request(path(a),{},'tools/list'),env);
 assert.deepEqual(exact.map(row=>row[5]),['qa','crawler']);
});
test('upstream errors and protocol failures never become successes',async()=>{
 const {env,exact}=db();
 const failing=makeHandler(async()=>{throw Error('private upstream message')});
 assert.equal((await hit(request(path(a)),env,failing)).status,503);
 assert.equal((await hit(new Request(base+path(a)),env)).status,405);
 assert.deepEqual(exact.map(row=>row.slice(4,7)),[['tool_call','normal','unavailable'],['protocol_request','normal','protocol_error']]);
 assert.doesNotMatch(JSON.stringify(exact),/private upstream/);
});
test('unknown or direct routes are not attributed',async()=>{
 const {env,exact}=db();assert.equal((await hit(request(path('not-a-valid-plugin')),env)).status,404);
 await hit(request('/mcp/claude'),env);assert.equal(exact.length,0);
 const forged=new Request(base+'/record',{method:'POST',headers:{authorization:'Bearer write'},body:JSON.stringify({domain:new URL(finderRoutes[a]).hostname,client:'claude-code',kind:'tool_call',success:true,plugin:a})});
 assert.equal((await hit(forged,env)).status,202);assert.equal(exact.length,0);
});
test('missing migration does not break legacy measurement or research; stats explicitly unavailable',async()=>{
 const {env,legacy}=db({unavailable:true});
 assert.equal((await hit(request(path(a)),env)).status,200);assert.ok(legacy.some(x=>x.sql.includes('INSERT INTO daily')));
 assert.equal((await hit(new Request(base+'/stats'),env)).status,401);
 const res=await hit(new Request(base+'/stats',{headers:{authorization:'Bearer read'}}),env);
 assert.equal(res.status,200);assert.equal((await res.json()).plugin_metrics,null);
});
test('owner dashboard shows observed plugin rows and labels coverage',async t=>{
 const row={plugin:a,domain:new URL(finderRoutes[a]).hostname,client:"claude-code",kind:"tool_call",traffic:"normal",outcome:"success",latency:"lt250ms",events:3};
 t.mock.method(globalThis,'fetch',async()=>Response.json({daily:[],active:[],from:'2026-12-20',to:'2026-12-26',plugin_metrics:[row]}));
 const response=await dashboard.fetch(new Request(base),{ANALYTICS_READ_TOKEN:'read'});
 const html=await response.text();assert.match(html,/Exact Finder plugin usage/);assert.ok(html.includes(a));assert.match(html,/not unique people or installations/);
});
