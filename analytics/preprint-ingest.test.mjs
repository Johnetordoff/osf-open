import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeHandler} from './collector.mjs';
const app=makeHandler(async()=>{throw Error('No upstream call expected')});
let writes=[];
const env={BIORXIV_INGEST_TOKEN:'bio',BIORXIV_QA_INGEST_TOKEN:'bio-qa',
  MEDRXIV_INGEST_TOKEN:'med',MEDRXIV_QA_INGEST_TOKEN:'med-qa',
  INGEST_TOKEN:'master',DB:{prepare(sql){return {bind(...params){return {sql,params}}}},async batch(rows){writes.push(...rows)}}};
const payload={operation:'biorxiv_search',outcome:'success',latency:'250-999ms'};
const send=(slug,token,data=payload,overrides={})=>app.fetch(new Request('https://example.test/finder-event/'+slug,{method:'POST',headers:{authorization:'Bearer '+token},body:JSON.stringify(data)}),{...env,...overrides});
const daily=()=>writes.find(x=>x.sql.includes('INSERT INTO daily')).params;
const quality=()=>writes.find(x=>x.sql.includes('INSERT INTO quality_daily')).params;
test('provider-specific successful aggregate with no identity',async()=>{writes=[];assert.equal((await send('biorxiv','bio')).status,202);assert.deepEqual(daily().slice(1),['biorxiv-finder.johnetordoff.chatgpt.site','chatgpt-live','tool_call',1,1,0,0]);assert.equal(quality()[3],'biorxiv_search');assert.equal(writes.length,2)});
test('separate medRxiv and explicit QA exclusion',async()=>{writes=[];assert.equal((await send('medrxiv','med-qa',{...payload,operation:'medrxiv_record'})).status,202);assert.deepEqual(daily().slice(1),['medrxiv-finder.johnetordoff.chatgpt.site','chatgpt-live','tool_call',0,0,1,0]);assert.equal(quality()[6],'qa')});
test('wrong provider, legacy master and missing keys fail closed',async()=>{writes=[];for(const k of ['bio','bio-qa','master',''])assert.equal((await send('medrxiv',k)).status,401);assert.equal((await send('biorxiv','bio',payload,{BIORXIV_INGEST_TOKEN:undefined})).status,401);assert.equal(writes.length,0)});
test('duplicate configured tokens cannot cross scopes',async()=>{writes=[];assert.equal((await send('biorxiv','bio',payload,{MEDRXIV_INGEST_TOKEN:'bio'})).status,401);assert.equal(writes.length,0)});
test('arbitrary fields, wrong operation, bad latency and invented outcomes rejected',async()=>{writes=[];for(const data of [{...payload,qa:true},{...payload,query:'private-test'},{...payload,operation:'medrxiv_record'},{...payload,latency:'1ms'},{...payload,outcome:'maybe'}])assert.equal((await send('biorxiv','bio',data)).status,400);assert.equal(writes.length,0)});
test('failed lookup never counts as success; fixed reason only',async()=>{writes=[];assert.equal((await send('biorxiv','bio',{...payload,outcome:'rate_limited'})).status,202);assert.deepEqual(daily().slice(-4),[1,0,0,0]);assert.equal(quality()[4],'rate_limited');assert.ok(JSON.stringify(writes).includes('tool_rate_limit'))});
test('quota/database failure returns truthful unavailability',async()=>{assert.equal((await send('biorxiv','bio',payload,{DB:{...env.DB,async batch(){throw Error('simulated quota')}}})).status,503)});
test('unknown scope unavailable',async()=>assert.equal((await send('third','bio')).status,404));
test('dashboard isolates Finder and leaves identity and missing-count coverage unknown',async()=>{
 const dashboard=(await import('./dashboard.mjs')).default;
 const prior=globalThis.fetch;
 try{
  globalThis.fetch=async()=>Response.json({daily:[],active:[],accounts:[],quality:[],from:'2026-12-20',to:'2026-12-20'});
  const response=await dashboard.fetch(new Request('https://example.test/domain/biorxiv-finder.johnetordoff.chatgpt.site'),{ANALYTICS_READ_TOKEN:'test'});
  const html=await response.text();assert.equal(response.status,200);
  assert.match(html,/Finder for bioRxiv/);assert.match(html,/Aggregate only; account identity and installations unmeasured/);
  assert.match(html,/Successful tool calls<\/div><strong>—<\/strong>/);
  assert.match(html,/Native site-account pairs<\/div><strong>—<\/strong>/);
  assert.match(html,/https:\/\/biorxiv-finder.johnetordoff.chatgpt.site\/mcp/);
 }finally{globalThis.fetch=prior;}
});
