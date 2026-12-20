// One bounded public smoke run. No retries; stop the affected profile on any error.
// Operator must coordinate provider quotas BEFORE launching. No credentials,
// downloaded files, external account access, or research writes.
import {createFinder,profiles} from './finder.mjs';
import assert from 'node:assert/strict';
const fixtures={
  earthdata:{id:'C1214470488-ASF',query:'SENTINEL-1A_SLC',expected:r=>r.shortName==='SENTINEL-1A_SLC'},
  sciencebase:{id:'58f7fadae4b0b7ea5451fc5c',query:'coastal',expected:r=>!!r.title},
  osti:{id:'1846021',query:'photovoltaic',expected:r=>r.doi==='10.25984/1846021' && /Photovoltaic Data Acquisition/i.test(r.title)}
};
const keys=process.argv.slice(2);
assert.ok(keys.length===1 && Object.hasOwn(fixtures,keys[0]),'Specify exactly one provider key');
const key=keys[0],f=fixtures[key];
let calls=0;
const app=createFinder(key,{fetcher:async (url,opts)=>{
  calls++;
  const res=await fetch(url,opts);
  // HTTP codes only; no raw request, headers, or payload.
  console.log(JSON.stringify({profile:key,call:calls,http:res.status}));
  if (res.status===429||res.status===503) {
    const v=res.headers.get('Retry-After')||'';
    const duration=/^\d+$/.test(v)?Number(v)*1000:Date.parse(v)-Date.now();
    console.log(JSON.stringify({profile:key,status:'cooldown',nextEligibleUTC:new Date(Date.now()+Math.max(3600000,Number.isFinite(duration)?duration:0)).toISOString()}));
  }
  return res;
}});
const brief=r=>({id:r.id,title:r.title,url:r.url,doi:r.doi??null,datasetVersion:r.datasetVersion??null,license:r.license??null,access:r.access});
async function invoke(name,args){
  const r=await app.call(key+'_'+name,args);
  if(r.isError) throw new Error(r.content[0].text);
  return r.structuredContent;
}
const delay=()=>new Promise(r=>setTimeout(r,1300));
try{
  const {record}=await invoke('record',{id:f.id});
  assert.equal(record.id,f.id);assert.ok(f.expected(record),'Known public record did not match expected metadata');
  assert.ok(record.title&&record.url.startsWith('https://'));
  console.log(JSON.stringify({profile:key,check:'exact',result:'pass',record:brief(record)}));
  await delay();
  const got=await invoke('search',{query:f.query,limit:5,page:1});
  assert.ok(got.records.length>0&&got.records.length<=5,'Search returned no bounded results');
  const first=got.records[0];
  console.log(JSON.stringify({profile:key,check:'search',result:'pass',count:got.records.length,record:brief(first)}));
  if(first.id===record.id){
    assert.equal(first.title,record.title);
    console.log(JSON.stringify({profile:key,check:'search exact identity',result:'pass',recordReused:true}));
  }else{
    await delay();
    const x=await invoke('record',{id:first.id});
    assert.equal(x.record.id,first.id);assert.equal(x.record.title,first.title);
    assert.equal(x.record.url,first.url);
    console.log(JSON.stringify({profile:key,check:'search exact identity',result:'pass',record:brief(x.record)}));
  }
  console.log(JSON.stringify({profile:key,status:'PASS_LIVE_API',calls,utc:new Date().toISOString()}));
}catch(e){console.log(JSON.stringify({profile:key,status:'UNVERIFIED',calls,reason:e.message,utc:new Date().toISOString()}));process.exitCode=1;}
