// 13 R1 repositories read through one fixed OpenAlex source or DataCite account each.
// Same shape as `finders` in adapters.mjs. Sources match university/r1_profiles.tsv.
import {LimitError,limitDetails,takeSlot} from '../limits.mjs';

const profiles={
 cmu:{key:'013',slug:'finder-for-carnegie-mellon-kilthub',school:'Carnegie Mellon University',title:'KiltHub',home:'https://kilthub.cmu.edu/',alex:'S7407050927'},
 drexel:{key:'022',slug:'finder-for-drexel-research-discovery',school:'Drexel University',title:'Drexel Research Discovery',home:'https://researchdiscovery.drexel.edu/',alex:'S7407064447'},
 ecu:{key:'024',slug:'finder-for-ecu-scholarship',school:'East Carolina University',title:'The ScholarShip',home:'https://thescholarship.ecu.edu/',alex:'S4306402312'},
 lehigh:{key:'042',slug:'finder-for-lehigh-preserve',school:'Lehigh University',title:'Lehigh Preserve',home:'https://preserve.lehigh.edu/',alex:'S7407055445'},
 montana:{key:'051',slug:'finder-for-montana-state-scholarworks',school:'Montana State University',title:'Montana State ScholarWorks',home:'https://scholarworks.montana.edu/',alex:'S4306402563'},
 ncsu:{key:'055',slug:'finder-for-ncsu-repository',school:'North Carolina State University',title:'NC State Repository',home:'https://repository.lib.ncsu.edu/',alex:'S4306402468'},
 neu:{key:'057',slug:'finder-for-northeastern-drs',school:'Northeastern University',title:'Digital Repository Service',home:'https://repository.library.northeastern.edu/',alex:'S4306400714'},
 tamu:{key:'080',slug:'finder-for-tamu-oaktrust',school:'Texas A&M University',title:'OAKTrust',home:'https://oaktrust.library.tamu.edu/',alex:'S4306400291'},
 ttu:{key:'081',slug:'finder-for-ttu-thinktech',school:'Texas Tech University',title:'ThinkTech',home:'https://ttu-ir.tdl.org/',alex:'S4306402519'},
 maine:{key:'132',slug:'finder-for-umaine-digitalcommons',school:'University of Maine',title:'DigitalCommons@UMaine',home:'https://digitalcommons.library.umaine.edu/',alex:'S4306402196'},
 jhu:{key:'039',slug:'finder-for-johns-hopkins-research-data',school:'Johns Hopkins University',title:'Johns Hopkins Research Data Repository',home:'https://archive.data.jhu.edu/',client:'gdcc.jhu',filter:''},
 // These two accounts also hold other collections, so every record's page must be on the home host.
 princeton:{key:'067',slug:'finder-for-princeton-data-commons',school:'Princeton University',title:'Princeton Data Commons',home:'https://datacommons.princeton.edu/discovery/',client:'pu.dataspace',filter:' AND prefix:10.34770'},
 uva:{key:'171',slug:'finder-for-uva-libradata',school:'University of Virginia',title:'LibraData',home:'https://dataverse.lib.virginia.edu/dataverse/libradata',client:'uva.libra',filter:' AND publisher:"University of Virginia Dataverse"'}
};
const version='0.1.0',maximum=4*1024*1024;
const sources={
 OpenAlex:{origin:'https://api.openalex.org',path:'/works',spacing:1100},
 DataCite:{origin:'https://api.datacite.org',path:'/dois',spacing:1100}
};
// [result notice, error notice]. Translations were drafted with AI and need a native speaker's review.
const copy={
 en:['Up to five matches from a public index, which may be incomplete. Metadata only; verify the source.','The source is unavailable or the request is invalid. Retry later only if the source allows.'],
 es:['Hasta cinco resultados de un índice público que puede estar incompleto. Solo metadatos; verifica la fuente.','La fuente no está disponible o la solicitud no es válida. Reintenta solo si la fuente lo permite.'],
 fr:['Cinq résultats au maximum, tirés d’un index public peut-être incomplet. Métadonnées uniquement ; vérifiez la source.','La source est indisponible ou la requête est invalide. Réessayez seulement si la source le permet.'],
 ar:['خمس نتائج كحد أقصى من فهرس عام قد يكون غير مكتمل. بيانات وصفية فقط؛ تحقق من المصدر.','المصدر غير متاح أو الطلب غير صالح. أعد المحاولة فقط إذا سمح المصدر.'],
 zh:['最多返回公开索引中的五条结果，索引可能不完整。仅提供元数据，请核实来源。','来源不可用或请求无效。仅在来源允许时重试。'],
 ru:['До пяти результатов из открытого индекса, который может быть неполным. Только метаданные; проверьте источник.','Источник недоступен или запрос недопустим. Повторите позже, если источник разрешает.']
};
const locales=Object.keys(copy);
const WORK=/^W[1-9]\d{0,19}$/,DOI=/^10\.\d{4,9}\/[a-z0-9._()/-]{1,180}$/i;
const headers={'cache-control':'no-store'};
const ok=(id,result)=>Response.json({jsonrpc:'2.0',id,result},{headers});
const bad=(id,code,message)=>Response.json({jsonrpc:'2.0',id,error:{code,message}},{headers});
const clean=(v,max)=>typeof v==='string'?v.slice(0,8192).replace(/<[^<>]{1,500}>/g,'').replace(/\p{C}/gu,' ').replace(/\s+/g,' ').trim().slice(0,max):'';
const validQuery=x=>typeof x==='string'&&x.trim()===x&&/^[\p{L}\p{M}\p{N}][\p{L}\p{M}\p{N} ,.'’&-]{1,79}$/u.test(x)&&!/(?:password|secret|api.key|bearer|token|private key|(?:\d[ -]*){7,})/i.test(x);
const validID=(c,x)=>typeof x==='string'&&(c.alex?WORK.test(x):DOI.test(x)&&!/\/\.{0,2}(?:\/|$)/.test(x));

function resolver(links){
 let doi;
 for(const x of links){
  if(typeof x!=='string'||x.length>350||x.includes('..'))continue;
  const h=/^https?:\/\/hdl\.handle\.net\/(\d+(?:\.\d+)*\/[a-z0-9._/-]+)$/i.exec(x);if(h)return 'https://hdl.handle.net/'+h[1];
  const d=/^https?:\/\/(?:dx\.)?doi\.org\/(10\.\d{4,9}\/[a-z0-9._()/-]+)$/i.exec(x);if(d)doi='https://doi.org/'+d[1];
 }
 return doi;
}
// Return null unless the record itself shows that it belongs to this repository.
function record(c,x){
 let id,title,names,date,url;
 if(c.alex){
  id=typeof x?.id==='string'?/^https:\/\/openalex\.org\/(W[1-9]\d{0,19})$/.exec(x.id)?.[1]:undefined;
  const here=(Array.isArray(x?.locations)?x.locations:[]).filter(l=>l?.source?.id==='https://openalex.org/'+c.alex&&l.source.type==='repository');
  if(!id||!here.length)return null;
  title=x.display_name;names=(Array.isArray(x.authorships)?x.authorships:[]).map(a=>a?.author?.display_name);date=x.publication_date;
  url=resolver(here.map(l=>l.landing_page_url))??x.id;
 }else{
  const a=x?.attributes;id=x?.id;
  if(!validID(c,id)||(a?.doi!==undefined&&(!validID(c,a.doi)||a.doi.toLowerCase()!==id.toLowerCase()))||a?.state!=='findable'||x.relationships?.client?.data?.id!==c.client)return null;
  if(typeof a.url!=='string'||!URL.canParse(a.url))return null;
  const landing=new URL(a.url);
  if(!['http:','https:'].includes(landing.protocol)||landing.username||landing.password||landing.hostname!==new URL(c.home).hostname)return null;
  title=a.titles?.[0]?.title;names=(Array.isArray(a.creators)?a.creators:[]).map(p=>p?.name);date=a.publicationYear&&String(a.publicationYear);url='https://doi.org/'+id;
 }
 title=clean(title,600);if(!title)return null;
 return {id,title,url,authors:names.slice(0,12).map(n=>clean(n,150)).filter(Boolean),authorCount:names.length,date:clean(date,30)||null,
  source:c.school,collection:c.title,access:'Public metadata only; confirm access and terms at original source.'};
}
async function get(c,env,suffix){
 const name=c.alex?'OpenAlex':'DataCite',{origin,path,spacing}=sources[name],host=new URL(origin).host;
 await takeSlot(env.DB,{source:host,spacing,perSource:240});
 const now=Date.now();
 const res=await fetch(origin+path+suffix,{redirect:'manual',signal:AbortSignal.timeout(25000),headers:{Accept:'application/json','User-Agent':'OpenScholarship-Finder/0.1 (+https://github.com/Johnetordoff/osf-open)'}});
 if(res.status===429||res.status===503){
  // Keep the pause a source asks for. A brief outage without one should not block everyone for an hour.
  const h=res.headers.get('retry-after')??'',asked=/^\d+$/.test(h)?now+Number(h)*1000:Date.parse(h)||0,until=Math.max(now+(res.status===429?3600000:60000),asked);
  await env.DB.prepare('INSERT INTO provider_hold VALUES (?,?) ON CONFLICT(source) DO UPDATE SET until_ms=max(until_ms,excluded.until_ms)').bind(host,until).run();
  await res.body?.cancel();throw new LimitError('provider_hold',until);
 }
 if(res.status===404||res.status===410){await res.body?.cancel();throw Error('filtered')}
 if(res.status!==200||!res.body){await res.body?.cancel();throw Error('provider_error')}
 const reader=res.body.getReader(),d=new TextDecoder();let body='',bytes=0;
 for(;;){const {value,done}=await reader.read();if(done)break;if((bytes+=value.byteLength)>maximum){await reader.cancel();throw Error('provider_error')}body+=d.decode(value,{stream:true})}
 return JSON.parse(body+d.decode());
}
const fields='id,display_name,publication_date,authorships,locations';
async function search(c,env,query){
 // Letters and numbers only for DataCite, whose queries have operators.
 const p=c.alex?{filter:'locations.source.id:'+c.alex,search:query,per_page:'5',select:fields}
  :{'client-id':c.client,'page[size]':'5','disable-facets':'true',query:query.toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu).join(' AND ')+c.filter};
 const body=await get(c,env,'?'+new URLSearchParams(p)),rows=c.alex?body?.results:body?.data;
 if(!Array.isArray(rows)||rows.length>5)throw Error('provider_error');
 // Treat every copy of an identifier as evidence. A conflicting or invalid
 // copy invalidates that identifier, not the unrelated hits on the same page.
 const accepted=new Map(),disputed=new Set();
 for(const row of rows){
  const raw=c.alex?(typeof row?.id==='string'?/^https:\/\/openalex\.org\/(W[1-9]\d{0,19})$/.exec(row.id)?.[1]:undefined):row?.id;
  const claims=[raw,...(c.alex?[]:[row?.attributes?.doi])].filter(x=>validID(c,x)).map(x=>x.toLowerCase());
  let r;try{r=record(c,row)}catch{r=null}
  if(!r||new Set(claims).size!==1||claims[0]!==r.id.toLowerCase()){
   for(const id of claims)disputed.add(id);continue;
  }
  const id=r.id.toLowerCase(),authors=c.alex?row.authorships:row.attributes.creators;
  // The displayed list is bounded; compare source author names beyond that bound.
  const signature=JSON.stringify([r,Array.isArray(authors)?authors.map(a=>c.alex?a?.author?.display_name:a?.name):null]);
  if(accepted.has(id)){
   if(accepted.get(id).signature!==signature)disputed.add(id);
  }else accepted.set(id,{r,signature});
 }
 const records=[...accepted].filter(([id])=>!disputed.has(id)).map(([,v])=>v.r);
 if(rows.length&&!records.length)throw Error('filtered');
 return {records,omitted:rows.length-records.length};
}
async function lookup(c,env,id){
 const body=await get(c,env,'/'+(c.alex?id+'?select='+fields:encodeURIComponent(id.toLowerCase())));
 const r=record(c,c.alex?body:body?.data);
 if(r?.id.toLowerCase()!==id.toLowerCase())throw Error('filtered');
 return {records:[r],omitted:0};
}
function tools(c){
 const tool=(name,description,field,max)=>({name,description,inputSchema:{type:'object',properties:{[field]:{type:'string',minLength:2,maxLength:max},locale:{type:'string',enum:locales,default:'en'}},required:[field],additionalProperties:false},
  annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:true,idempotentHint:true}});
 const at=c.title+' at '+c.school,index=c.alex?'OpenAlex':'DataCite';
 return [tool('search','Find up to five public records from '+at+', as listed by '+index+'. Public keywords only. No full text.','query',80),
  tool('lookup','Check an exact returned '+(c.alex?'OpenAlex work ID':'DOI')+' within '+at+'. Metadata only.','id',200)];
}
export const finders=Object.fromEntries(Object.entries(profiles).map(([key,c])=>[key,{cfg:c,tools:tools(c),ok,bad,run:async(params,env,id,req)=>{
 const op=params.name,a=params.arguments??{},locale=locales.includes(a?.locale)?a.locale:'en',field=op==='search'?'query':'id';
 const channel=req.headers.get('x-finder-test')==='registry-qa'?'declared_registry_qa':'anonymous_unverified',start=Date.now();let outcome,result,isError=false;
 try{
  if(typeof a!=='object'||Array.isArray(a)||Object.keys(a).some(k=>k!==field&&k!=='locale')||!locales.includes(a.locale??'en')||!(op==='search'?validQuery(a.query):validID(c,a.id)))throw Error('input');
  const {records,omitted}=await (op==='search'?search(c,env,a.query):lookup(c,env,a.id));
  outcome=records.length?'success':'empty';
  result={locale,source:c.title,collection:c.alex??c.client,index:c.alex?'OpenAlex':'DataCite',count:records.length,omitted,records,notice:copy[locale][0]};
 }catch(e){
  isError=true;outcome=['throttled','filtered','input'].includes(e?.message)?e.message:'provider_error';
  result={locale,status:outcome,records:[],...limitDetails(e),notice:copy[locale][1]};
 }
 try{await env.DB.prepare('INSERT INTO finder_quality VALUES (?,?,?,?,?,?,1,?) ON CONFLICT(day,product,version,channel,operation,outcome) DO UPDATE SET calls=calls+1,elapsed_ms=elapsed_ms+excluded.elapsed_ms').bind(new Date().toISOString().slice(0,10),c.slug,version,channel,op,outcome,Date.now()-start).run()}catch{return bad(id,-32000,'Service temporarily unavailable')}
 return ok(id,{isError,content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result});
}}]));
