import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {createFinder,profiles} from './finder.mjs';

const rows={
  earthdata:{id:'C1000000001-TEST',title:'Synthetic collection',version_id:'001',data_center:'TEST',summary:'Synthetic metadata'},
  sciencebase:{id:'0123456789abcdef01234567',title:'Synthetic data release',summary:'Synthetic metadata'},
  osti:{osti_id:'1234567',title:'Synthetic report',doi:'https://doi.org/10.9999/test',authors:['Synthetic Author'],description:'Synthetic metadata'}
};
const wrap=(key,row,many)=>key==='earthdata'?{feed:{entry:many?[row]:[row]}}:key==='sciencebase'?(many?{items:[row]}:row):[row];
function kit(key, responses){
  let ms=100, calls=[];
  const app=createFinder(key,{now:()=>ms,fetcher:async(url,opts)=>{
    calls.push({url:new URL(url),opts});
    const r=responses.shift();if(r instanceof Response)return r;
    assert.notEqual(r,undefined);
    return new Response(JSON.stringify(r),{status:200,headers:{'Content-Type':'application/json'}});
  }});
  return {app,calls,advance:(n=1200)=>ms+=n};
}
for(const key of Object.keys(rows)){
  const row=rows[key],id=row.id||row.osti_id;
  test(key+' search + exact record, no redirects or writes',async()=>{
    const {app,calls,advance}=kit(key,[wrap(key,row,true),wrap(key,row,false)]);
    const s=await app.call(key+'_search',{query:'coastal & sediment',limit:5,page:2});
    assert.equal(s.structuredContent.records[0].id,id);
    assert.equal(s.structuredContent.records[0].title,row.title);
    assert.equal(s.structuredContent.nextPage,null);
    advance();
    const exact=await app.call(key+'_record',{id});
    assert.equal(exact.structuredContent.record.id,id);
    assert.equal(exact.structuredContent.record.license,null);
    for(const c of calls){assert.equal(c.url.origin,profiles[key].origin);assert.equal(c.opts.method,'GET');assert.equal(c.opts.redirect,'manual');}
    assert.equal(calls[0].url.searchParams.get(key==='earthdata'?'keyword':'q'),'coastal & sediment');
    assert.equal(calls[0].url.searchParams.get(key==='sciencebase'?'offset':key==='earthdata'?'page_num':'page'),key==='sciencebase'?'5':'2');
  });
  test(key+' rejects invalid id, private-looking query and extra fields without network',async()=>{
    const {app,calls}=kit(key,[]);
    for(const args of [{id:'https://example.org/private'},{id:id+'/../secret'},{id,token:'secret'}]){
      assert.equal((await app.call(key+'_record',args)).isError,true);
    }
    for(const args of [{query:'token=secret'},{query:'foo',limit:1},{query:'foo',page:26},{query:'https://example.org'},{query:'foo',extra:'bad'}]){
      assert.equal((await app.call(key+'_search',args)).isError,true);
    }
    assert.equal(calls.length,0);
  });
  test(key+' rejects a mismatched ID and malformed search envelope, then recovers',async()=>{
    const wrong=key==='earthdata'?{...row,id:'C1000000002-TEST'}:key==='sciencebase'?{...row,id:'1123456789abcdef01234567'}:{...row,osti_id:'1234568'};
    const {app,advance}=kit(key,[wrap(key,wrong,false),{},wrap(key,row,false)]);
    assert.equal((await app.call(key+'_record',{id})).isError,true);
    advance();assert.equal((await app.call(key+'_search',{query:'test'})).isError,true);
    advance();assert.equal((await app.call(key+'_record',{id})).structuredContent.record.id,id);
  });
  test(key+' honors Retry-After without a second request, correct recovery after cooldown',async()=>{
    const {app,calls,advance}=kit(key,[new Response('',{status:429,headers:{'Retry-After':'7200'}}),wrap(key,row,false)]);
    assert.equal((await app.call(key+'_record',{id})).isError,true);
    advance(3_600_001);
    assert.equal((await app.call(key+'_record',{id})).isError,true);
    assert.equal(calls.length,1);
    advance(3_600_000);
    assert.equal((await app.call(key+'_record',{id})).structuredContent.record.id,id);
    assert.equal(calls.length,2);
  });
  test(key+' exact lookup rejects redirect, 403, oversized response',async()=>{
    for(const response of [new Response('',{status:302,headers:{Location:'https://example.org'}}),new Response('',{status:403}),new Response('{}',{headers:{'content-length':'4000001'}})]){
      const {app,calls}=kit(key,[response]);assert.equal((await app.call(key+'_record',{id})).isError,true);assert.equal(calls.length,1);
    }
  });
  test(key+' real stdio executable exposes only source-specific tools',()=>{
    const path=fileURLToPath(new URL('./finder.mjs',import.meta.url));
    const messages=[{jsonrpc:'2.0',id:1,method:'initialize',params:{protocolVersion:'2025-11-25'}},{jsonrpc:'2.0',id:2,method:'tools/list'},{jsonrpc:'2.0',id:3,method:'tools/call',params:{name:'unknown',arguments:{}}}];
    const proc=spawnSync(process.execPath,[path,key],{input:messages.map(x=>JSON.stringify(x)).join('\n')+'\n',encoding:'utf8',timeout:5000});
    assert.equal(proc.status,0,proc.stderr);
    const result=proc.stdout.trim().split('\n').map(JSON.parse);
    assert.deepEqual(result[1].result.tools.map(t=>t.name),[key+'_search',key+'_record']);
    assert.equal(result[2].error.code,-32602);
  });
}
test('unknown provider cannot be launched',()=>assert.throws(()=>createFinder('__proto__'),/invalid/));
test('OSTI DOI and author normalization, exact ID and canonical link',async()=>{
  const {app}=kit('osti',[[rows.osti]]);
  const r=(await app.call('osti_record',{id:rows.osti.osti_id})).structuredContent.record;
  assert.equal(r.doi,'10.9999/test');assert.equal(r.url,'https://www.osti.gov/biblio/1234567');
  assert.deepEqual(r.authors,['Synthetic Author']);
});

function page(key,items) {
  return key==='earthdata'?{feed:{entry:items}}:key==='sciencebase'?{items}:items;
}
for(const [key,row] of Object.entries(rows)){
  const id=row.id||row.osti_id;
  test(key+' ordinary search followed by exact lookup waits without a false 429',async()=>{
    let time=500;
    const requests=[],waits=[];
    const app=createFinder(key,{now:()=>time,sleep:async ms=>{waits.push(ms);time+=ms;},
      fetcher:async()=>{requests.push(time);return Response.json(wrap(key,row,requests.length===1));}});
    const found=await app.call(key+'_search',{query:'public test'});
    const exact=await app.call(key+'_record',{id:found.structuredContent.records[0].id});
    assert.equal(exact.structuredContent.record.id,id);
    assert.deepEqual(requests,[500,1600]);
    assert.deepEqual(waits,[1100]);
  });
  test(key+' a timer waking one millisecond early keeps pacing without a false queue error',async()=>{
    let time=500;
    const requests=[],waits=[];
    const app=createFinder(key,{now:()=>time,sleep:async ms=>{waits.push(ms);time+=ms-1;},
      fetcher:async()=>{requests.push(time);return Response.json(wrap(key,row,requests.length===1));}});
    await app.call(key+'_search',{query:'coastal'});
    const exact=await app.call(key+'_record',{id});
    assert.equal(exact.structuredContent.record.id,id);
    assert.deepEqual(requests,[500,1600]);
    assert.deepEqual(waits,[1100,2]);
  });
  test(key+' rechecks queued calls after a throttle and honors an HTTP date',async()=>{
    let time=Date.UTC(2026,0,1),calls=0;
    const until=new Date(time+7_200_000).toUTCString();
    const app=createFinder(key,{now:()=>time,sleep:async ms=>{time+=ms;},
      fetcher:async()=>++calls===1?new Response(null,{status:503,headers:{'Retry-After':until}}):Response.json(wrap(key,row,false))});
    const results=await Promise.all([app.call(key+'_search',{query:'public test'}),app.call(key+'_record',{id})]);
    assert.ok(results.every(r=>r.isError&&r.content[0].text.includes('7200 seconds')));
    assert.equal(calls,1);
    time+=7_200_000;
    assert.equal((await app.call(key+'_record',{id})).structuredContent.record.id,id);
    assert.equal(calls,2);
  });
  test(key+' handles invalid, private and duplicate rows without losing the next page',async()=>{
    const items=[null,{...row,title:'Should never return',visibility:'private'},row,row,{}];
    const {app}=kit(key,[page(key,items)]);
    const found=await app.call(key+'_search',{query:'sediment'});
    const data=found.structuredContent;
    assert.equal(data.count,1);
    assert.equal(data.records[0].id,id);
    assert.equal(data.omittedCount,4);
    assert.equal(data.warnings.length,1);
    assert.equal(data.nextPage,2);
    assert.doesNotMatch(found.content[0].text,/Should never return/);
  });
  test(key+' distinguishes no matches, all-invalid pages and private exact records',async()=>{
    const {app,advance}=kit(key,[page(key,[]),page(key,[{},null]),wrap(key,{...row,public:false},false)]);
    const empty=await app.call(key+'_search',{query:'test'});
    assert.equal(empty.structuredContent.count,0);
    assert.equal(empty.structuredContent.nextPage,null);
    advance();
    assert.equal((await app.call(key+'_search',{query:'test'})).isError,true);
    advance();
    assert.equal((await app.call(key+'_record',{id})).isError,true);
  });
  test(key+' suppresses credential patterns before I/O and allows ordinary public terms',async()=>{
    const {app,calls}=kit(key,[page(key,[row])]);
    for(const query of ['  Bearer example', 'foo view_only = example', 'signature=example', 'client_secret: example',
                        'authorization: example', 'example@example.org', 'public\u202equery']) {
      const result=await app.call(key+'_search',{query});
      assert.equal(result.isError,true);
      assert.equal(result.content[0].text.includes(query),false);
    }
    assert.equal(calls.length,0);
    assert.equal((await app.call(key+'_search',{query:'token frequency'})).structuredContent.count,1);
    assert.equal(calls.length,1);
  });
  test(key+' refuses a chunked oversize body and preserves a usable next response',async()=>{
    let cancelled=false;
    const body=new ReadableStream({start(c){c.enqueue(new Uint8Array(4_000_001));},cancel(){cancelled=true;}});
    const {app,advance}=kit(key,[new Response(body),wrap(key,row,false)]);
    const bad=await app.call(key+'_record',{id});
    assert.equal(bad.isError,true);
    assert.match(bad.content[0].text,/size limit/);
    assert.equal(cancelled,true);
    advance();
    assert.equal((await app.call(key+'_record',{id})).structuredContent.record.id,id);
  });
}
test('OSTI never truncates a DOI and distinguishes unreported from partial author lists',async()=>{
  const base=rows.osti;
  const {app,advance}=kit('osti',[[{...base,doi:'10.9999/test'+'a'.repeat(300),authors:null}],
    [{...base,doi:'doi:10.9999/test',authors:Array(32).fill('Example Author')}],
    [{...base,doi:'10.9999/../test',authors:[]}]]);
  const get=async()=>(await app.call('osti_record',{id:base.osti_id})).structuredContent.record;
  const first=await get();
  assert.equal(first.doi,null);
  assert.equal(first.authorCount,null);
  assert.equal(first.authorsPartial,null);
  advance();
  const second=await get();
  assert.equal(second.doi,'10.9999/test');
  assert.equal(second.authorCount,32);
  assert.equal(second.authors.length,30);
  assert.equal(second.authorsPartial,true);
  advance();
  const last=await get();
  assert.equal(last.doi,null);
  assert.equal(last.authorCount,0);
  assert.equal(last.authorsPartial,false);
});
test('NASA and USGS omit scripts and credential-shaped response metadata',()=>{
  const record=profiles.earthdata.map({...rows.earthdata,title:'<script>hidden</script> Ocean &amp; ice',
    summary:'https://example.invalid/?signature=example'});
  assert.equal(record.title,'Ocean & ice');
  assert.equal(record.summary,null);
  assert.equal(profiles.sciencebase.map({...rows.sciencebase,summary:'<style>hidden</style>',body:'Visible text'}).summary,'Visible text');
});

test('ScienceBase allows for its slow public search',async t=>{
  const waits=[];
  t.mock.method(AbortSignal,'timeout',ms=>{waits.push(ms);return new AbortController().signal;});
  for(const key of ['sciencebase','osti']){
    const app=createFinder(key,{fetcher:async()=>Response.json(key==='osti'?[]:{items:[]})});
    assert.equal((await app.call(key+'_search',{query:'coast'})).isError,undefined);
  }
  assert.deepEqual(waits,[30000,12000]);
});
