import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createRecordCache,editDraft,validateDraftChanges} from './finders/evidence.mjs';

test('record cache hits, exact expiry, explicit refresh, and failed refresh invalidate the cached value',async()=>{
  let tick=1000,n=0;
  const cache=createRecordCache({ttlMs:15,maxEntries:2,now:()=>tick});
  const load=async()=>({number:++n});
  const a=await cache.get('x',load);
  assert.equal(a.lookup.cacheHit,false);assert.equal(a.value.number,1);
  tick+=14;
  const b=await cache.get('x',load);
  assert.equal(b.lookup.cacheHit,true);assert.equal(b.lookup.ageMs,14);
  tick++;
  assert.equal((await cache.get('x',load)).value.number,2);
  assert.equal((await cache.get('x',load,true)).value.number,3);
  await assert.rejects(cache.get('x',async()=>{throw new Error('failed');},true),/failed/);
  assert.equal((await cache.get('x',load)).lookup.cacheHit,false);
});
test('record cache bounds memory and evicts least recently used records',async()=>{
  const cache=createRecordCache({maxEntries:2,maxBytes:30});
  const get=key=>cache.get(key,async()=>({identifier:key}));
  await get('a');await get('b');await get('a');await get('c');
  assert.equal((await get('a')).lookup.cacheHit,true);
  assert.equal((await get('b')).lookup.cacheHit,false);
  const big=async()=>({data:'x'.repeat(100)});
  assert.equal((await cache.get('big',big)).lookup.cacheHit,false);
  assert.equal((await cache.get('big',big)).lookup.cacheHit,false);
});
test('draft edits are reversible proposals; source identity, attribution and access remain intact',()=>{
  const record={id:'fixture',title:'Original',doi:'10.1234/fixture',url:'https://doi.org/10.1234/fixture',authors:['Source Author'],authorCount:2,published:'2024-01-01',license:'CC0',version:'2'};
  const before=JSON.stringify(record);
  const edited=editDraft(record,'Fixture',{title:'Edited',notes:'Local annotation'});
  assert.equal(edited.source.citation.title,'Original');assert.equal(edited.draft.title,'Edited');
  assert.equal(edited.draft.creatorCount,2);assert.equal(edited.draft.doi,record.doi);assert.equal(edited.source.access.reportedLicense,'CC0');
  assert.equal(JSON.stringify(record),before);
  assert.equal(editDraft(record,'Fixture',{}).draft.title,'Original');
  assert.equal(editDraft(record,'Fixture',{publicationDate:null}).draft.year,null);
  assert.throws(()=>validateDraftChanges({license:'changed'}),/invalid/);
  assert.throws(()=>validateDraftChanges({publicationDate:'2024-02-30'}),/invalid/);
  assert.throws(()=>validateDraftChanges({creators:['token: secret']}),/invalid/);
  assert.throws(()=>validateDraftChanges({notes:'x'.repeat(1001)}),/invalid/);
});
