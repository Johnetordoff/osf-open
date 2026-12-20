import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createRecordCache,editDraft,validateDraftChanges,researchBrief,citeRecord,compareRecords} from './finders/evidence.mjs';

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
test('public draft references remain usable and contact details stay out of exports',()=>{
  validateDraftChanges({notes:'Compare https://doi.org/10.1234/example with the previous edition.'});
  for (const value of ['name@example.invalid', 'view_only: private', 'client-secret=private',
                       'https://example.invalid/file?X-Amz-Signature=private']) {
    assert.throws(()=>validateDraftChanges({creators:['Public Name',value]}),/invalid/);
    assert.throws(()=>validateDraftChanges({notes:value}),/invalid/);
  }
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

const reference = {
  id:"example.1", title:"Field observations", authors:["Lee, K.", "Coastal Science and Society"],
  authorCount:2, version:2, date:"2026-04-07", publisher:"Test Press", license:"CC0",
  doi:"10.1234/example.1", url:"https://doi.org/10.1234/example.1"
};

test('draft exports apply proposed edits, retain identifiers and label unverified provenance without including notes',()=>{
  const draft=editDraft(reference,"Fixture",{title:"Updated & checked",publicationDate:"2024-02-29",
    creators:["Muñoz, Ana", "Research and Development"],publisher:"Test Labs",notes:"Do not copy this note"});
  const {bibtex,ris}=draft.draftExports;
  assert.match(bibtex,/title = \{\{Updated \\& checked\}\}/);
  assert.match(bibtex,/author = \{\{Muñoz, Ana\} and \{Research and Development\}\}/);
  assert.match(ris,/AU  - Muñoz, Ana\r\nAU  - Research and Development/);
  for (const text of [bibtex,ris]) {
    assert.ok(text.includes("Test Labs") && text.includes("2024") && text.includes(reference.doi));
    assert.match(text,/Unverified local draft/);
    assert.doesNotMatch(text,/Do not copy this note|Field observations|Test Press/);
  }
  for (const format of ["bibtex","ris"]) {
    const out=citeRecord(reference,"Fixture",format);
    assert.equal(out.format,format);
    assert.ok(out.citation.includes("Field observations") && out.citation.includes("Test Press"));
    assert.doesNotMatch(out.citation,/Unverified local draft/);
  }
  assert.throws(()=>citeRecord(reference,"Fixture","invalid"),/invalid/);
});

test('source fields cannot insert RIS tags or terminate BibTeX records',()=>{
  const malicious={...reference,title:"quoted }},\r\n@misc{another, \\\\input{bad}\\u2028%$#_^~",
    authors:["Author\r\nER  - \nTY  - FAKE","Group\u2028AU  - Other"]};
  const bib=citeRecord(malicious,"Fixture","bibtex").citation;
  const ris=citeRecord(malicious,"Fixture","ris").citation;
  assert.equal(bib.match(/^@/gm).length,1);
  assert.match(bib,/\\textbraceright\{\}/);
  assert.doesNotMatch(bib,/\\input\{/);
  assert.equal(ris.match(/^TY  - /gm).length,1);
  assert.equal(ris.match(/^ER  - /gm).length,1);
  assert.equal(ris.match(/^AU  - /gm).length,2);
  for (const notes of ["  Bearer example","?view_only = private","bad\u2028TI  - title","bad\u0085line"]) {
    assert.throws(()=>validateDraftChanges({notes}),/invalid/);
  }
});

test('machine exports require a title and known complete attribution, including after a reset',()=>{
  const cut={...reference,authorCount:5};
  const partial=editDraft(cut,"Fixture",{creators:[...reference.authors]});
  assert.equal(partial.draft.creatorCount,5);
  assert.deepEqual(partial.draftExports,{bibtex:null,ris:null});
  assert.ok(partial.warnings.some(w=>w.includes("complete list")));
  assert.equal(citeRecord(cut,"Fixture","bibtex").citation,null);
  assert.equal(editDraft(reference,"Fixture",{title:null}).draftExports.ris,null);
  assert.equal(editDraft(reference,"Fixture",{creators:[]}).draftExports.bibtex,null);
  const fixed=editDraft(cut,"Fixture",{creators:["Corrected Author"]});
  assert.equal(fixed.draft.creatorCount,1);
  assert.match(fixed.draftExports.ris,/AU  - Corrected Author/);
  assert.equal(editDraft(cut,"Fixture",{}).draftExports.bibtex,null);
  assert.equal(researchBrief({authors:"bad",authorCount:-1},"Fixture").citation.creatorCount,null);
});

test('comparison detects reordered authors and treats matching truncated prefixes as unknown',()=>{
  const status=(a,b,field)=>compareRecords(a,b,"Fixture").comparison.find(row=>row.field===field).status;
  const cut={...reference,authorCount:7};
  assert.equal(status(reference,reference,"creators"),"same_reported_value");
  assert.equal(status(reference,{...reference,authors:[...reference.authors].reverse()},"creators"),"different_reported_value");
  assert.equal(status(cut,reference,"creators"),"unknown");
  assert.equal(status({...cut,authors:[]},cut,"creators"),"unknown");
  assert.equal(status({access:"unknown"},{access:"unknown"},"fileStatus"),"unknown");
  assert.equal(compareRecords({},{},"Fixture").relationship,"unknown");
});

test('unavailable manifests, confirmed empty lists and reported file restrictions stay distinct',()=>{
  const brief=record=>researchBrief({...reference,files:[],...record},"Fixture");
  for (const withheld of [{fileCount:null},{fileCount:3,fileStatus:"embargoed"},{fileCount:0,access:"restricted"}]) {
    const {access}=brief(withheld);
    assert.equal(access.listedFiles,null);
    assert.equal(access.filesPartial,null);
  }
  const empty=brief({fileCount:0});
  assert.equal(empty.access.listedFiles,0);
  assert.equal(empty.access.filesPartial,false);
  const partial=brief({fileCount:5,files:[{restricted:true},{restricted:false}]});
  assert.equal(partial.access.restrictedFilesListed,1);
  assert.equal(partial.access.filesPartial,true);
  assert.ok(partial.warnings.some(w=>w.includes("restricted")));
  assert.equal(brief({fileCount:1,files:[{}]}).access.restrictedFilesListed,null);
});

test('coincident lookups share a fetch and recover after failures or clock rollback',async()=>{
  let tick=2000, calls=0;
  const cache=createRecordCache({now:()=>tick});
  const load=async()=>({number:++calls});
  const responses=await Promise.all(Array.from({length:12},()=>cache.get('a',load)));
  assert.equal(calls,1);
  assert.equal(responses.filter(x=>x.lookup.sharedRequest).length,11);
  tick-=1;
  assert.equal((await cache.get('a',load)).value.number,2);
  const fail=async()=>{throw new Error('unavailable')};
  const pair=await Promise.allSettled([cache.get('a',fail,true),cache.get('a',load)]);
  assert.ok(pair.every(x=>x.status==='rejected'));
  assert.equal((await cache.get('a',load)).value.number,3);
});
