// No network. Each mocked request must match the expected provider and route.
import test from 'node:test';
import assert from 'node:assert/strict';
import { citation, recordView, runTool } from '../plugins/finder-for-zenodo/scripts/server.mjs';

const sample = (id, author='Sample Author')=>({
  id, parent:{id:'250',pids:{doi:{identifier:'10.5281/zenodo.250'}}},
  pids:{doi:{identifier:'10.5281/zenodo.'+id}},
  access:{files:'public',record:'public'}, versions:{index:2,is_latest:true},
  metadata:{title:'Example', publication_date:'2024', creators:[{person_or_org:{name:author}}]},
  files:{enabled:true,count:1,entries:{'data file.csv':{size:8,checksum:'md5:'+'a'.repeat(32)}}}
});
function mock(t,handler){
  return t.mock.method(globalThis,'fetch',async(url,options)=>{
    const u=new URL(url);
    assert.equal(u.origin,'https://zenodo.org');
    assert.equal(options.redirect,'manual');
    return handler(u);
  });
}
const inspect = record=>runTool('inspect_zenodo_record',{record,refresh:true});

test('A concept redirect keeps the concrete release and its DOI',async t=>{
  const request=mock(t, u=>{
    if(u.pathname==='/api/records/250')return new Response(null,{status:302,headers:{Location:'/api/records/251'}});
    assert.equal(u.pathname,'/api/records/251');
    return Response.json(sample(251));
  });
  const {record,checks}=await inspect('https://doi.org/10.5281/zenodo.250');
  assert.equal(request.mock.callCount(),2);
  assert.equal(record.id,'251');
  assert.equal(record.doi,'10.5281/zenodo.251');
  assert.equal(record.conceptDoi,'10.5281/zenodo.250');
  assert.equal(record.versionIndex,2);
  assert.match(checks[0],/concept identifier/);
  assert.equal(record.files[0].url,'https://zenodo.org/records/251/files/data%20file.csv?download=1');
  const uncredited=sample(251);
  delete uncredited.metadata.creators;
  assert.equal(recordView(uncredited,true).creatorCount,null);
  const incomplete=sample(251);
  incomplete.metadata.creators.push({});
  const untitled=sample(251);
  delete untitled.metadata.title;
  for (const raw of [uncredited,incomplete,untitled]){
    for (const format of ['bibtex','ris'])assert.throws(()=>citation(raw,format),/incomplete/);
    assert.match(citation(raw,'apa'),/10\.5281\/zenodo\.251/);
  }
});

test('Exact lookups reject malformed IDs, mismatched releases and foreign redirects',async t=>{
  const request=mock(t, u=>{
    if(u.pathname==='/api/records/253')return new Response(null,{status:302,headers:{Location:'https://example.invalid/api/records/253'}});
    if(u.pathname==='/api/records/254')return Response.json(sample([254]));
    return Response.json(sample(251));
  });
  await assert.rejects(inspect('252'),/did not match/);
  await assert.rejects(inspect('253'),/redirect/);
  await assert.rejects(inspect('254'),/did not match/);
  assert.equal(request.mock.callCount(),3);
});

test('Search preserves valid hits and distinguishes a lower bound from a last page',async t=>{
  mock(t, u=>{
    const page=Number(u.searchParams.get('page'));
    const invalid=page===1?sample([252]):{id:252,metadata:{title:' '}};
    return Response.json({hits:{hits:[sample(251),invalid],total:{value:'4',relation:page===3?'eq':'gte'}}});
  });
  for(const [page,expected] of [[1,true],[2,null],[3,false]]){
    const result=await runTool('search_zenodo',{query:'erosion',limit:2,page});
    assert.equal(result.count,1);
    assert.equal(result.omittedCount,1);
    assert.equal(result.warnings.length,1);
    assert.equal(result.hasMore,expected);
    assert.equal(result.total,4);
  }
});

test('Public records exclude hidden and restricted file links, and incomplete manifests preclude diffs',async t=>{
  const first=sample(255);
  first.files.entries['hidden.csv']={access:{hidden:true},size:1};
  first.files.entries['embargoed.csv']={access:{embargo:{active:true}},size:2};
  first.files.entries['private.csv']={access:'Private',size:3};
  first.files.entries['restricted.csv']={restricted:true,size:4};
  // Even if an upstream count matches just the public subset, the manifest is incomplete.
  const view=recordView(first,true);
  assert.deepEqual(view.files.map(x=>x.name),['data file.csv']);
  assert.equal(view.filesTruncated,true);
  assert.equal(recordView({...first,files:{enabled:false}},true).access,'metadata-only');
  mock(t,u=>Response.json(u.pathname.endsWith('/255')?first:sample(256)));
  const {files}=await runTool('compare_zenodo_records',{first:'255',second:'256'});
  assert.match(files.note,/incomplete/);
  assert.deepEqual(files.matching,[]);
});

test('Author substitutions and conflicting version-family IDs remain visible',async t=>{
  const second=sample(258,'Other Author');
  second.parent.id='999';
  mock(t,u=>Response.json(u.pathname.endsWith('/257')?sample(257):second));
  const result=await runTool('compare_zenodo_records',{first:'257',second:'258'});
  assert.match(result.relationship,/unconfirmed/);
  assert.ok(result.warnings.some(w=>w.includes('disagree')));
  assert.deepEqual(result.changes.find(c=>c.field==='creators').second,['Other Author']);
  assert.deepEqual(result.files.matching,['data file.csv']);
});

test('Search filters credential-shaped terms before any request',async t=>{
  const request=mock(t,()=>assert.fail('Unexpected network call'));
  for(const query of ['   Bearer secret','view_only=secret','api-key=secret','TOKEN: private']){
    await assert.rejects(runTool('search_zenodo',{query}),/credentials/);
  }
  assert.equal(request.mock.callCount(),0);
});

test('A chunked response is bounded even without a Content-Length header',async t=>{
  let cancelled=false,remaining=10;
  const chunk=new Uint8Array(1024*1024).fill(32);
  mock(t,()=>new Response(new ReadableStream({
    pull(controller){if(remaining--)controller.enqueue(chunk);else controller.close();},
    cancel(){cancelled=true;}
  })));
  await assert.rejects(inspect('259'),/too large/);
  assert.equal(cancelled,true);
});

test('A stalled Zenodo read is repeated, but refusals and errors are not',async t=>{
  const stall=()=>{throw new DOMException('stalled','TimeoutError');};
  let replies=[];
  const request=mock(t,()=>replies.shift()());
  replies=[stall,()=>Response.json(sample(251))];
  assert.equal((await inspect('251')).record.id,'251');
  assert.equal(request.mock.callCount(),2);

  replies=[stall,stall,stall,()=>assert.fail('No fourth request')];
  await assert.rejects(inspect('251'),/timed out/);
  assert.equal(request.mock.callCount(),5);

  for(const [reply,message] of [
    [()=>new Response(null,{status:500}),/HTTP 500/],
    [()=>new Response(null,{status:404}),/did not find/],
    [()=>{throw new TypeError('offline');},/could not be reached/],
    [()=>new Response(null,{status:429,headers:{'Retry-After':'60'}}),/rate limit/]
  ]){
    const before=request.mock.callCount();
    replies=[reply,()=>assert.fail('Unexpected repeat')];
    await assert.rejects(inspect('251'),message);
    assert.equal(request.mock.callCount(),before+1);
  }
});
