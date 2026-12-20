// One read-only DataCite operation per eligible shared-host window.
// Do not run against a cooling-down provider. No automatic retries or fallback.
import {createFinder,profiles} from './finder.mjs';
import {pathToFileURL} from 'node:url';
export const fixtures=Object.freeze({
  smithsonian:{id:'10.25573/data.9922148',query:'herbarium',titleWords:['herbarium','images','fern'],source:'Smithsonian Figshare'},
  crick:{id:'10.25418/crick.24962133.v1',query:'CDKL5',titleWords:['CDKL5'],source:'Crick Figshare'},
  janelia:{id:'10.25378/janelia.6845348.v4',query:'visual cortex',titleWords:['visual cortex'],source:'Janelia Figshare'},
  usda:{id:'10.15482/usda.adc/35043409.v1',query:'rangeland',titleWords:['rangeland'],source:'USDA Ag Data Commons'}
});
export function parseGate(args,now=Date.now()){
  const [key,phase,flag,deadline,...extra]=args;
  if(!Object.hasOwn(fixtures,key)||!['exact','search'].includes(phase)||flag!=='--not-before'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(deadline||'')||extra.length)throw Error('Specify one institution, exact or search, and --not-before verified shared-host UTC deadline.');
  const time=Date.parse(deadline);
  if(!Number.isFinite(time))throw Error('Invalid UTC deadline');
  return {key,phase,deadline,eligible:now>=time};
}
export async function probe(gate,{fetcher=fetch,now=Date.now,log=console.log}={}){
  const {key,phase,eligible,deadline}=gate;
  if(!eligible||now()<Date.parse(deadline)){log({profile:key,phase,status:'SKIPPED_COOLDOWN',nextEligibleUTC:deadline,calls:0});return false;}
  const f=fixtures[key];let calls=0,throttle=false;
  const app=createFinder(key,{fetcher:async(url,opt)=>{
    if(++calls!==1)throw Error('probe budget');
    const r=await fetcher(url,opt);
    log({profile:key,phase,http:r.status});
    if(r.status===429||r.status===503){
      throttle=true;const raw=r.headers.get('Retry-After')?.trim()||'';
      const ms=/^\d+$/.test(raw)?Number(raw)*1000:Date.parse(raw)-now();
      log({profile:key,status:'COOLDOWN',nextEligibleUTC:new Date(now()+Math.max(3_600_000,Number.isFinite(ms)?ms:0)).toISOString()});
    }
    return r;
  },now});
  try{
    const result=await app.call(key+(phase==='exact'?'_record':'_search'),phase==='exact'?{id:f.id}:{query:f.query,limit:5,page:1});
    if(result.isError)throw Error(result.content[0].text);
    const records=phase==='exact'?[result.structuredContent.record]:result.structuredContent.records;
    if(!records.length||records.length>5||records.some(r=>!profiles[key].pattern.test(r.id)||r.url!=='https://doi.org/'+r.id||!r.title))throw Error('Unverified scoped metadata');
    if(phase==='exact'&&(records[0].id!==f.id||!f.titleWords.some(word=>records[0].title.toLowerCase().includes(word.toLowerCase()))))throw Error('Known public record identity or title did not match');
    log({profile:key,phase,status:phase==='exact'?'PASS_EXACT_API':'PASS_SEARCH_API',calls,records:records.map(({id,title,url,license,access})=>({id,title,url,license,access})),utc:new Date(now()).toISOString()});return true;
  }catch{log({profile:key,phase,status:throttle?'THROTTLED':'UNVERIFIED',calls,utc:new Date(now()).toISOString()});return false;}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{const gate=parseGate(process.argv.slice(2));if(!await probe(gate,{log:o=>console.log(JSON.stringify(o))}))process.exitCode=1;}
  catch(e){console.error(e.message);process.exitCode=1;}
}
