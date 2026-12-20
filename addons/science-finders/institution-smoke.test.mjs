import test from 'node:test';
import assert from 'node:assert/strict';
import {fixtures,parseGate,probe} from './institution-smoke.mjs';
const now=()=>Date.parse('2026-12-20T06:00:00Z');
const gate=(key,phase='exact',d='2026-12-20T05:59:00Z')=>parseGate([key,phase,'--not-before',d],now());
test('cannot run with missing or invalid UTC gate',()=>{
  for(const a of [[],['crick','exact'],['crick','exact','--not-before','not a date'],['all','exact','--not-before','2026-12-20T05:59:00Z']])assert.throws(()=>parseGate(a,now()));
});
test('future shared cooldown prevents all network requests',async()=>{
  let calls=0;const log=[];
  assert.equal(await probe(gate('crick','exact','2026-12-20T07:00:00Z'),{now,log:x=>log.push(x),fetcher:async()=>{calls++;throw Error('unexpected');}}),false);
  assert.equal(calls,0);assert.equal(log[0].status,'SKIPPED_COOLDOWN');
});
const hosts={smithsonian:'smithsonian.figshare.com',crick:'crick.figshare.com',janelia:'janelia.figshare.com',usda:'agdatacommons.nal.usda.gov'};
for(const [key,f] of Object.entries(fixtures)){
  for(const phase of ['exact','search'])test(key+' '+phase+' checks identity within one-call budget',async()=>{
    let calls=0;const log=[];
    const row={id:f.id,type:'dois',attributes:{doi:f.id,state:'findable',url:'https://'+hosts[key]+'/example',titles:[{title:'Fixture '+f.titleWords[0]}]}};
    assert.equal(await probe(gate(key,phase),{now,log:r=>log.push(r),fetcher:async(u,o)=>{calls++;assert.equal(new URL(u).origin,'https://api.datacite.org');assert.equal(o.method,'GET');return new Response(JSON.stringify({data:phase==='exact'?row:[row]}));}}),true);
    assert.equal(calls,1);assert.equal(log.at(-1).status,phase==='exact'?'PASS_EXACT_API':'PASS_SEARCH_API');
  });
}
test('429 records cooldown and never retries',async()=>{
  let calls=0;const log=[];
  assert.equal(await probe(gate('crick'),{now,log:x=>log.push(x),fetcher:async()=>{calls++;return new Response('',{status:429,headers:{'Retry-After':'7200'}});}}),false);
  assert.equal(calls,1);assert.equal(log.find(x=>x.status==='COOLDOWN').nextEligibleUTC,'2026-12-20T08:00:00.000Z');assert.equal(log.at(-1).status,'THROTTLED');
});
