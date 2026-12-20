import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createFinder,profiles} from './finder.mjs';
const blsSurvey={status:'REQUEST_SUCCEEDED',Results:{survey:[{survey_abbreviation:'TU',survey_name:'American Time Use'}]}};
const epa=[{TRI_FACILITY_ID:'12345ABCDEF1234',FACILITY_NAME:'Example Research Plant',CITY_NAME:'Example',STATE_ABBR:'PA'}];
const noaa={stations:[{id:'9414290',name:'San Francisco',state:'CA'}]};
const fixtures={
  epa:{q:'Research',id:'12345ABCDEF1234',search:epa,exact:epa},
  noaa:{q:'San Francisco',id:'9414290',search:noaa,exact:noaa},
  blm:{q:'Cadastral',id:'Cadastral',search:{folders:['Cadastral']},exact:{services:[{name:'Cadastral/Example',type:'MapServer'}]}},
  bls:{q:'Time Use',id:'survey:TU',search:blsSurvey,exact:blsSurvey},
};
for(const [key,id,host] of [
  ['smithsonian','10.25573/data.9922148','smithsonian.figshare.com'],
  ['crick','10.25418/crick.24962133.v1','crick.figshare.com'],
  ['janelia','10.25378/janelia.6845348.v4','janelia.figshare.com'],
  ['usda','10.15482/usda.adc/35043409.v1','agdatacommons.nal.usda.gov']
]){
  const row={type:'dois',id,attributes:{doi:id,state:'findable',url:'https://'+host+'/example',titles:[{title:'Synthetic Public Dataset'}],publicationYear:2024}};
  fixtures[key]={q:'dataset',id,search:{data:[row]},exact:{data:row}};
}
const kit=(key,items)=>{
  let stamp=1;const calls=[];
  return {calls,advance:()=>stamp+=1200,app:createFinder(key,{now:()=>stamp,fetcher:async(u,o)=>{
    calls.push({url:new URL(u),opts:o});const x=items.shift();assert.notEqual(x,undefined);return new Response(JSON.stringify(x));}})};
};
for(const [key,f] of Object.entries(fixtures)){
  test(key+' search and exact lookup, bounded GET only',async()=>{
    const {app,calls,advance}=kit(key,[f.search,f.exact]);
    const s=await app.call(key+'_search',{query:f.q});assert.equal(s.structuredContent?.records[0]?.id,f.id,JSON.stringify(s));
    advance();const x=await app.call(key+'_record',{id:f.id});assert.equal(x.structuredContent?.record?.id,f.id,JSON.stringify(x));
    for(const c of calls){assert.equal(c.url.origin,profiles[key].origin);assert.equal(c.opts.method,'GET');assert.equal(c.opts.redirect,'manual');}
  });
  test(key+' rejects private query and path injection before network',async()=>{
    const {app,calls}=kit(key,[]);
    for(const id of ['https://evil.test','../secret',f.id+'/../bad','%2fsecret'])assert.equal((await app.call(key+'_record',{id})).isError,true);
    assert.equal((await app.call(key+'_search',{query:'api_key=secret'})).isError,true);assert.equal(calls.length,0);
  });
  test(key+' fails closed on malformed search and exact response',async()=>{
    const {app,advance}=kit(key,[{},{}]);assert.equal((await app.call(key+'_search',{query:f.q})).isError,true);
    advance();assert.equal((await app.call(key+'_record',{id:f.id})).isError,true);
  });
  test(key+' stdio lists exactly two provider-specific read-only tools',()=>{
    const x=spawnSync(process.execPath,['finder.mjs',key],{cwd:new URL('.',import.meta.url),input:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list'})+'\n',encoding:'utf8',timeout:5000});
    assert.equal(x.status,0,x.stderr);const t=JSON.parse(x.stdout).result.tools;
    assert.deepEqual(t.map(x=>x.name),[key+'_search',key+'_record']);assert(t.every(x=>x.annotations.readOnlyHint));
  });
}
test('BLM exact folder lists only scoped service IDs',async()=>{
  const {app}=kit('blm',[{services:[{name:'Elsewhere/Example',type:'MapServer'}]}]);
  assert.equal((await app.call('blm_record',{id:'Cadastral'})).isError,true);
});
test('BLS series observations retain reported values and time period',async()=>{
  const id='LNS14000000',data={status:'REQUEST_SUCCEEDED',Results:{series:[{seriesID:id,data:[{year:'2024',period:'M01',periodName:'January',value:'3.7',footnotes:[{}]}]}]}};
  const {app}=kit('bls',[data]);const r=await app.call('bls_record',{id});assert.equal(r.structuredContent.record.observations[0].value,'3.7');
});
test('EPA query prevents path separator injection',async()=>{
  const {app,calls}=kit('epa',[]);assert.equal((await app.call('epa_search',{query:'name/equals/other'})).isError,true);assert.equal(calls.length,0);
});
for(const key of ['smithsonian','crick','janelia','usda']){
  test(key+' rejects other host, non-findable metadata and mismatched DOI',async()=>{
    const f=fixtures[key],r=f.exact.data;
    const {app,advance}=kit(key,[{data:{...r,attributes:{...r.attributes,url:'https://example.org/wrong'}}},{data:{...r,attributes:{...r.attributes,state:'draft'}}},{data:{...r,attributes:{...r.attributes,doi:'10.9999/other'}}}]);
    for(let i=0;i<3;i++){assert.equal((await app.call(key+'_record',{id:f.id})).isError,true);advance();}
  });
}

for(const key of ['noaa','blm','bls']){
  test(key+' skips invalid and duplicate directory rows before matching and pagination',async()=>{
    const build=items=>key==='noaa'?{stations:items}:key==='blm'?{folders:items}:
      {status:'REQUEST_SUCCEEDED',Results:{survey:items}};
    const make=i=>key==='noaa'?{id:String(1000000+i),name:'Example '+i}:key==='blm'?'Example_'+i:
      {survey_abbreviation:'A'+i,survey_name:'Example '+i};
    const valid=Array.from({length:6},(_,i)=>make(i));
    const data=build([null,valid[0],...valid]);
    const {app,advance}=kit(key,[data,data,build(valid.slice(0,5)),build([null])]);
    const search=async page=>app.call(key+'_search',{query:'Example',page});
    const first=(await search(1)).structuredContent;
    assert.equal(first.count,5);assert.equal(first.skippedCatalogCount,2);
    assert.equal(first.nextPage,2);assert.equal(first.warnings.length,1);
    advance();const second=(await search(2)).structuredContent;
    assert.equal(second.count,1);assert.equal(second.nextPage,null);
    assert.ok(!first.records.some(r=>r.id===second.records[0].id));
    advance();assert.equal((await search(1)).structuredContent.nextPage,null);
    advance();assert.equal((await search(1)).isError,true);
  });
}
for(const key of ['smithsonian','crick','janelia','usda']){
  test(key+' keeps valid DataCite hits while omitting malformed DOIs, noncanonical ports and private rows',async()=>{
    const f=fixtures[key],r=f.exact.data;
    const patch=attrs=>({...r,attributes:{...r.attributes,...attrs}});
    const port=patch({url:r.attributes.url.replace('/example',':444/example')});
    const hidden=patch({visibility:'private'});
    const {app,advance}=kit(key,[{data:[patch({doi:[r.id]}),port,hidden,r]},{data:port},{data:hidden}]);
    const found=await app.call(key+'_search',{query:f.q});
    assert.equal(found.structuredContent.count,1);
    assert.equal(found.structuredContent.records[0].id,f.id);
    assert.equal(found.structuredContent.omittedCount,3);
    for(const ignored of [port,hidden]){
      advance();assert.equal((await app.call(key+'_record',{id:f.id})).isError,true);
    }
  });
}
test('EPA skips unverified rows and preserves raw page boundaries',async()=>{
  const row=epa[0];
  const {app,calls}=kit('epa',[[null,row,row,{...row,VISIBLE:false},{}]]);
  const page=(await app.call('epa_search',{query:'plant',page:2})).structuredContent;
  assert.equal(page.nextPage,3);assert.equal(page.count,1);assert.equal(page.omittedCount,4);
  assert.ok(calls[0].url.pathname.endsWith('/6:10/json'));
});
