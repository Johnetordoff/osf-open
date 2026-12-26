import {LimitError,limitDetails,sharedPage,takeSlot} from '../limits.mjs';
// National indexes serve many Finders each. Other sources keep the default of 40.
const hourly={'api.gbif.org':240,'api.us.socrata.com':240,'api.datacite.org':240};
const version='1.0.0';
const metricVersion=key=>products[key]?.release||'0.1.0';
export const products={
 'open-new-york':{productTitle:'Finder for Open New York State',title:'Open New York — statewide catalog',kind:'socrata',domain:'data.ny.gov',src:'https://data.ny.gov/',probe:'parks',candidate:true},
 'connecticut-open-data':{title:'Connecticut Open Data',kind:'socrata',domain:'data.ct.gov',src:'https://data.ct.gov/',probe:'transportation',candidate:true},
 'delaware-open-data':{title:'Delaware Open Data',kind:'socrata',domain:'data.delaware.gov',src:'https://data.delaware.gov/',probe:'bridges',candidate:true},
 'new-jersey-open-data':{title:'New Jersey Open Data',kind:'socrata',domain:'data.nj.gov',src:'https://data.nj.gov/',probe:'municipalities',candidate:true},
 'ans-malacology':{title:'Academy of Natural Sciences Malacology',kind:'gbif',dataset:'86b50d88-f762-11e1-a439-00145eb45e9a',src:'https://www.gbif.org/dataset/86b50d88-f762-11e1-a439-00145eb45e9a',probe:'Nautilus',release:'0.2.0'},
 'nybg-herbarium':{title:'New York Botanical Garden Herbarium',kind:'gbif',dataset:'d415c253-4d61-4459-9d25-4015b9084fb0',src:'https://www.gbif.org/dataset/d415c253-4d61-4459-9d25-4015b9084fb0',probe:'Quercus',release:'0.2.0'},
 'harvard-mcz':{title:'Harvard Museum of Comparative Zoology',kind:'gbif',dataset:'4bfac3ea-8763-4f4b-a71a-76a6f5f243d3',src:'https://www.gbif.org/dataset/4bfac3ea-8763-4f4b-a71a-76a6f5f243d3',probe:'Rana',release:'0.2.0'},
 'harvard-herbaria':{title:'Harvard University Herbaria',kind:'gbif',dataset:'861e6afe-f762-11e1-a439-00145eb45e9a',src:'https://www.gbif.org/dataset/861e6afe-f762-11e1-a439-00145eb45e9a',probe:'Quercus',release:'0.2.0'},
 'nyc-open-data':{title:'NYC Open Data',kind:'socrata',domain:'data.cityofnewyork.us',src:'https://opendata.cityofnewyork.us/',probe:'air quality',release:'0.2.0'},
 'cambridge-open-data':{title:'Cambridge Open Data',kind:'socrata',domain:'data.cambridgema.gov',src:'https://data.cambridgema.gov/',probe:'trees',release:'0.2.0'},
 'analyze-boston':{title:'Analyze Boston',kind:'ckan',domain:'data.boston.gov',src:'https://data.boston.gov/',probe:'311',release:'0.2.0'},
 'dandi':{title:'DANDI Archive',kind:'dandi',src:'https://dandiarchive.org/',probe:'Neuropixels',release:'0.3.0'},
 'tufts-dataverse':{productTitle:'Finder for Tufts Dataverse',title:'Tufts Dataverse collection',kind:'dataverse',subtree:'tufts',src:'https://dataverse.harvard.edu/dataverse/tufts',probe:'research',release:'0.2.0'},
 'jpal-dataverse':{productTitle:'Finder for MIT J-PAL Dataverse',title:'MIT J-PAL Dataverse collection',kind:'dataverse',subtree:'jpal',src:'https://dataverse.harvard.edu/dataverse/jpal',probe:'education',release:'0.2.0'},
 'open-data-philly':{title:'OpenDataPhilly',kind:'jkan',src:'https://opendataphilly.org/',probe:'parks',release:'0.3.0'},
 'massgis':{title:'MassGIS Data Hub',kind:'hub',src:'https://gis.data.mass.gov/',probe:'wetlands',release:'0.3.0'},
 'dvrpc':{title:'DVRPC Traffic Data',kind:'esri',src:'https://arcgis.dvrpc.org/portal/rest/services/transportation/TrafficCounts/FeatureServer',probe:'traffic',release:'0.3.0'},
 'physionet':{productTitle:'Finder for PhysioNet DOI Catalog',title:'PhysioNet DOI catalog',kind:'datacite',host:'physionet.org',pathPrefix:'/content/',src:'https://physionet.org/',probe:'ECG',release:'0.3.0'},
 'gnomad':{title:'Broad gnomAD',kind:'gnomad',src:'https://gnomad.broadinstitute.org/',probe:'BRCA1',release:'0.3.0'},
 'genie':{productTitle:'Finder for AACR Project GENIE',title:'AACR Project GENIE public registry release documentation',kind:'genie',src:'https://aacrprojectgenie.org/data/',probe:'registry',release:'0.4.0'},
 'genie-publications':{title:'AACR Project GENIE public research citations',kind:'genie-pubs',src:'https://aacrprojectgenie.org/data/',probe:'precision medicine',release:'0.4.0'},
 'columbia-academic-commons':{title:'Columbia Academic Commons',kind:'columbia-datacite',src:'https://academiccommons.columbia.edu/',probe:'climate'},

};
const origins=new Set(['data.ny.gov','data.ct.gov','data.delaware.gov','data.nj.gov','www.ebi.ac.uk','www.ebi.ac.uk:443','www.ncbi.nlm.nih.gov','eutils.ncbi.nlm.nih.gov','clinicaltrials.gov','dataverse.harvard.edu','repository.cshl.edu','api.datacite.org','www.cbioportal.org','api.gbif.org','api.us.socrata.com','data.cityofnewyork.us','data.cambridgema.gov','data.boston.gov','api.dandiarchive.org','digital.sciencehistory.org','opendataphilly.org','gis.data.mass.gov','arcgis.dvrpc.org','gnomad.broadinstitute.org','commons.wikimedia.org','aacrprojectgenie.org']);
const clean=x=>typeof x==='string'?x.normalize('NFC').replace(/[\p{Cc}\p{Cs}\u202a-\u202e\u2066-\u2069]/gu,' ').replace(/\s+/g,' ').trim().slice(0,1500):'';
const norm=x=>clean(x).toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const queryOK=q=>typeof q==='string' && q.trim()===q && /^[\p{L}\p{M}\p{N}][\p{L}\p{M}\p{N} ,.'’&-]{1,79}$/u.test(q)&&!/(?:password|secret|api.key|bearer|token|private key|\d{7,})/i.test(q);
const lookupOK=x=>typeof x==='string'&&x.length<200&&/^[A-Za-z0-9][A-Za-z0-9_.:/~-]*$/.test(x)&&!x.includes('..')&&!x.includes('://');
const url=(base,p)=>base+'?'+new URLSearchParams(p);
function rec(id,title,source,more={}){if(!lookupOK(id)||!clean(title)||!source.startsWith('https://'))return null;return {id,title:clean(title),url:source,...more}}
function uniq(rows){const m=new Map();for(const r of rows)if(r){if(m.has(r.id)&&m.get(r.id).title!==r.title)throw new Error('scope_conflict');m.set(r.id,r)}return [...m.values()].slice(0,5)}
const strip=s=>clean(s.replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&apos;/g,"'"));
const tags=(str,t)=>[...str.matchAll(new RegExp('<'+t+'(?:\\s[^>]*)?>([\\s\\S]*?)<\\/'+t+'>','gi'))].map(x=>strip(x[1]));
const chunks=(str,t)=>[...str.matchAll(new RegExp('<'+t+'(?:\\s[^>]*)?>([\\s\\S]*?)<\\/'+t+'>','gi'))].map(x=>x[1]);
async function provider(env,endpoint,mode='json',post=null){
 const u=new URL(endpoint);
 if(u.protocol!=='https:'||!origins.has(u.host)||u.username||u.password||u.hash)throw new Error('rejected');
 // Persistent provider budget shared by all public callers; fail closed.
 await takeSlot(env.DB,{source:u.host,spacing:800,perSource:hourly[u.host]??40});
 if(post&&(u.origin!=='https://gnomad.broadinstitute.org'||u.pathname!=='/api'))throw new Error('rejected');
 const res=await fetch(u,{...(post?{method:'POST',body:JSON.stringify(post)}:{}),redirect:'manual',signal:AbortSignal.timeout(12000),headers:{...(post?{'content-type':'application/json'}:{}),accept:mode==='json'?'application/json':'text/plain,application/xml,text/xml,text/html','User-Agent':'OpenScholarship-Finder/0.1 (+https://github.com/Johnetordoff/osf-open)'}});
 if([401,403,429,503].includes(res.status)){let h=res.headers.get('retry-after')||'',n=/^\d+$/.test(h)?Date.now()+Number(h)*1000:Date.parse(h);await env.DB.prepare('INSERT INTO provider_hold VALUES (?,?) ON CONFLICT(source) DO UPDATE SET until_ms=max(until_ms,excluded.until_ms)').bind(u.host,Math.max(Number.isFinite(n)?n:0,Date.now()+3600000)).run();await res.body?.cancel();throw new LimitError('provider_hold',Math.max(Number.isFinite(n)?n:0,Date.now()+3600000))}
 if(res.status===404){await res.body?.cancel();return null}
 if(!res.ok||!res.body){await res.body?.cancel();throw new Error('provider_error')}
 const reader=res.body.getReader(),d=new TextDecoder();let body='',n=0;
 for(;;){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>2000000){await reader.cancel();throw new Error('provider_error')}body+=d.decode(value,{stream:true})}body+=d.decode();
 if(mode==='text')return body;
 try{return JSON.parse(body)}catch{throw new Error('provider_error')}
}
export async function searchOrLookup(cfg,op,v,get){
 const exact=op==='lookup';let rows=[];
 if(cfg.kind==='gbif'){
  const base='https://api.gbif.org/v1/occurrence';
  if(exact&&!/^\d{1,16}$/.test(v))throw new Error('rejected');
  const d=await get(exact?base+'/'+v:url(base+'/search',{datasetKey:cfg.dataset,q:v,limit:'10'}));
  const hits=exact?(d?[d]:[]):d?.results;if(!Array.isArray(hits))throw new Error('provider_error');
  // Deliberately return no specimen locations, coordinates, collector names or raw records.
  rows=hits.filter(x=>x.datasetKey===cfg.dataset&&x.key&&x.scientificName).map(x=>rec(String(x.key),x.scientificName,'https://www.gbif.org/occurrence/'+x.key,{kind:'Public specimen occurrence metadata',datasetKey:cfg.dataset,access:'See original record license and restrictions'}));
 }else if(cfg.kind==='socrata'){
  if(exact&&!/^[a-z0-9]{4}-[a-z0-9]{4}$/.test(v))throw new Error('rejected');
  const data=await get(exact?'https://'+cfg.domain+'/api/views/'+v+'.json':url('https://api.us.socrata.com/api/catalog/v1',{domains:cfg.domain,q:v,only:'dataset',limit:'10'}));
  const hits=exact?(data?[{resource:data,metadata:{domain:cfg.domain},permalink:'https://'+cfg.domain+'/d/'+data.id}]:[]):data?.results;if(!Array.isArray(hits))throw new Error('provider_error');
  rows=hits.map(x=>{const r=x.resource||{};let u;try{u=new URL(x.permalink)}catch{return null}
    if(x.metadata?.domain!==cfg.domain||u.protocol!=='https:'||u.hostname!==cfg.domain||!/^([a-z0-9]{4}-[a-z0-9]{4})$/.test(r.id||'')||!u.pathname.endsWith('/'+r.id)||!r.name||r.private===true||r.viewType&&r.viewType!=='tabular'||r.type&&r.type!=='dataset')return null;
    return rec(r.id,r.name,'https://'+cfg.domain+'/d/'+r.id,{kind:'Public civic dataset metadata',access:'Check dataset terms and source restrictions'});});
 }else if(cfg.kind==='ckan'){
  const base='https://'+cfg.domain+'/api/3/action/';
  if(exact&&!/^[a-z0-9][a-z0-9_-]{0,100}$/i.test(v))throw new Error('rejected');
  const d=await get(exact?url(base+'package_show',{id:v}):url(base+'package_search',{q:v,rows:'10'}));
  if(!d?.success)throw new Error('provider_error');
  const hits=exact?(d.result?[d.result]:[]):d.result?.results;if(!Array.isArray(hits))throw new Error('provider_error');
  rows=hits.filter(x=>x.private===false&&x.state==='active'&&x.name&&x.id&&x.title).map(x=>rec(x.id,x.title,'https://'+cfg.domain+'/dataset/'+encodeURIComponent(x.name),{kind:'Public CKAN dataset metadata',access:'Check dataset terms and source restrictions'}));
 }else if(cfg.kind==='dandi'){
  if(exact&&!/^\d{6}$/.test(v))throw new Error('rejected');
  const base='https://api.dandiarchive.org/api/dandisets/';
  const d=await get(exact?base+v+'/':url(base,{search:v,page_size:'10',draft:'false',empty:'false',embargoed:'false'}));
  const hits=exact?(d?[d]:[]):d?.results;if(!Array.isArray(hits))throw new Error('provider_error');
  rows=hits.map(x=>{const ver=x.most_recent_published_version;const release=ver?.version;if(!ver||x.embargo_status!=='OPEN'||!/^\d{6}$/.test(x.identifier)||!ver.name||!/^0\.\d{6}\.\d{4}$/.test(release||''))return null;
   return rec(x.identifier,ver.name,'https://dandiarchive.org/dandiset/'+x.identifier+'/'+release,{kind:'Published open Dandiset metadata',access:'Check original license; no assets retrieved'});});
 }else if(cfg.kind==='shi-commons'){
  const base='https://commons.wikimedia.org/w/api.php';
  if(exact&&!/^commons-[1-9][0-9]{1,12}$/.test(v))throw Error('rejected');
  const params={action:'query',format:'json',formatversion:'2',prop:'extlinks|info|imageinfo',inprop:'url',ellimit:'50',iiprop:'extmetadata',iiextmetadatafilter:'LicenseShortName|ObjectName|Credit'};
  if(exact)params.pageids=v.slice(8);
  else Object.assign(params,{generator:'search',gsrnamespace:'6',gsrsearch:'"Science History Institute" '+v.split(' ').map(w=>'"'+w.replace(/[^\p{L}\p{M}\p{N}]/gu,'')+'"').join(' '),gsrlimit:'15'});
  const d=await get(url(base,params));if(d?.error)throw Error('provider_error');
  const hits=d?.query?.pages??[];if(!Array.isArray(hits))throw Error('provider_error');
  const seen=new Set();
  for(const x of hits.sort((a,b)=>(a.index??0)-(b.index??0))){
   if(x.ns!==6||!Number.isSafeInteger(x.pageid)||x.pageid<1||!x.title?.startsWith('File:'))continue;
   const links=(x.extlinks||[]).map(l=>l.url||l['*']).filter(l=>typeof l==='string');
   // Some public DPLA transfers preserve the source URL in rendered credit metadata.
   const metadata=x.imageinfo?.[0]?.extmetadata||{};
   for(const l of String(metadata.Credit?.value||'').matchAll(/https:\/\/digital\.sciencehistory\.org\/works\/[a-z0-9]{5,40}/gi)) links.push(l[0]);
   const works=[...new Set(links.map(l=>l.match(/^https:\/\/digital\.sciencehistory\.org\/works\/([a-z0-9]{5,40})\/?$/i)?.[1]).filter(Boolean))];
   if(works.length!==1||seen.has(works[0]))continue;seen.add(works[0]);
   const canonical='https://commons.wikimedia.org/wiki/Special:Redirect/page/'+x.pageid;
   const title=clean(x.title.replace(/^File:/,''));
   rows.push(rec('commons-'+x.pageid,title,canonical,{kind:'Public Commons file metadata linked to an SHI work; partial contributed collection',originalRecord:'https://digital.sciencehistory.org/works/'+works[0],license:strip(String(metadata.LicenseShortName?.value||'')),access:'Check Commons and original rights; original repository not contacted'}));
  }
 }else if(cfg.kind==='genie'){
  if(exact&&!/^registry-[1-9][0-9]?\.[0-9]+-public$/.test(v))throw Error('rejected');
  const d=await get(cfg.src,'text');if(typeof d!=='string')throw Error('provider_error');
  const paragraphs=chunks(d,'p').map(x=>strip(x.replace(/&reg;|&#174;|&#xAE;/gi,'®')));
  // Only a concrete published registry release, never a future, private or BPC version.
  const matches=paragraphs.map(p=>p.match(/AACR Project GENIE\s*®?\s+([1-9][0-9]?\.[0-9]+-public)\s+was released in\s+([A-Za-z]+\s+20[0-9]{2})/i)).filter(Boolean);
  const versions=[...new Set(matches.map(x=>x[1].toLowerCase()))];if(versions.length!==1)throw Error('provider_error');
  const release=versions[0],id='registry-'+release,title='AACR Project GENIE Registry '+release;
  if(exact?id===v:norm(v).split(' ').every(t=>norm(title+' public release data cancer genomic registry '+matches[0][2]).includes(t)))rows=[rec(id,title,cfg.src,{kind:'Official public release documentation (not a data API)',releaseDate:matches[0][2],access:'Underlying Synapse or cBioPortal data require an account and terms; no patient records accessed'})];
 }else if(cfg.kind==='genie-pubs'){
  if(exact&&!/^pmid:[0-9]{5,10}$/.test(v))throw Error('rejected');
  const query='TITLE:"AACR Project GENIE" AND '+(exact?'SRC:MED AND EXT_ID:'+v.slice(5):v.split(' ').map(t=>'"'+t.replace(/[^\p{L}\p{M}\p{N}]/gu,'')+'"').join(' AND '));
  const d=await get(url('https://www.ebi.ac.uk/europepmc/webservices/rest/search',{query,format:'json',resultType:'lite',pageSize:'10'}));
  const hits=d?.resultList?.result;if(!Array.isArray(hits))throw Error('provider_error');
  rows=hits.filter(x=>x.source==='MED'&&/^[0-9]{5,10}$/.test(x.pmid||'')&&/AACR Project GENIE/i.test(x.title||'')).map(x=>rec('pmid:'+x.pmid,x.title,'https://pubmed.ncbi.nlm.nih.gov/'+x.pmid+'/',{kind:'Public literature explicitly naming AACR Project GENIE; not patient-level data',releaseDocumentation:cfg.src,access:'Publication citation only; verify full text rights and actual data-access terms'}));
 }else if(cfg.kind==='shi'){
  const base='https://digital.sciencehistory.org';
  if(exact&&!/^[a-z0-9]{5,40}$/i.test(v))throw new Error('rejected');
  if(exact){
   const d=await get(base+'/works/'+v+'.xml','text');if(!d)return [];
   const title=tags(d,'dc:title')[0];if(!title)throw Error('provider_error');
   rows=[rec(v,title,base+'/works/'+v,{kind:'Public collection work metadata',access:'Check institution rights statement'})];
  }else{
   const d=await get(url(base+'/catalog.atom',{q:v}),'text');if(!d||!/<(?:atom:)?feed\b/i.test(d))throw Error('provider_error');
   for(const item of chunks(d,'entry')){
    const title=tags(item,'title')[0];
    const links=[...item.matchAll(/<link\b[^>]*\bhref=['"]([^'"]+)['"]/gi)].map(x=>x[1]);
    const ids=links.map(l=>l.match(/^(?:https:\/\/digital\.sciencehistory\.org)?\/works\/([a-z0-9]{5,40})(?:\.xml)?$/i)?.[1]).filter(Boolean);
    if(ids.length&&ids.every(id=>id===ids[0]))rows.push(rec(ids[0],title,base+'/works/'+ids[0],{kind:'Public collection work metadata',access:'Check institution rights statement'}));
   }
  }
 }else if(cfg.kind==='jkan'){
  const base='https://opendataphilly.org';if(exact&&!/^[a-z0-9][a-z0-9-]{1,150}$/.test(v))throw Error('rejected');
  const d=await get(base+'/datasets.json');if(!Array.isArray(d))throw Error('provider_error');
  rows=d.map(x=>{const slug=String(x.url||'').match(/^(?:https:\/\/opendataphilly\.org)?\/datasets\/([a-z0-9][a-z0-9-]{1,150})\/?$/)?.[1];if(!slug||!x.title)return null;
   if(exact?slug!==v:!norm(v).split(' ').every(t=>norm([x.title,x.organization,x.notes,String(x.tags||''),String(x.category||'')].join(' ')).includes(t)))return null;
   return rec(slug,x.title,base+'/datasets/'+slug+'/',{kind:'Public JKAN dataset catalog metadata',access:'Check publisher and resource license'});
  });
 }else if(cfg.kind==='hub'){
  const base='https://gis.data.mass.gov/api/search/v1/collections/dataset/items';
  if(exact&&!/^[a-f0-9]{32}(?:_[0-9]+)?$/i.test(v))throw Error('rejected');
  const d=await get(exact?base+'/'+v:url(base,{q:v,limit:'10'}));const hits=exact?(d?[d]:[]):d?.features;if(!Array.isArray(hits))throw Error('provider_error');
  rows=hits.map(x=>{const a=x.properties||{};if(!/^[a-f0-9]{32}(?:_[0-9]+)?$/i.test(x.id||'')||a.access&&a.access!=='public')return null;
   return rec(x.id,a.title,base+'/'+x.id,{kind:'MassGIS public dataset catalog metadata',access:'Check source license; no feature rows retrieved'});
  });
 }else if(cfg.kind==='esri'){
  const base=cfg.src;if(exact&&!/^traffic-[0-9]{1,5}$/.test(v))throw Error('rejected');
  const id=exact?v.slice(8):null;const d=await get(url(exact?base+'/'+id:base,{f:'json'}));if(!d||d.error)throw Error('provider_error');
  const hits=exact?[d]:[...(d.layers||[]),...(d.tables||[])];if(!Array.isArray(hits))throw Error('provider_error');
  rows=hits.map(x=>{if(!Number.isSafeInteger(x.id)||!x.name||x.id<0)return null;
   if(!exact&&!norm(v).split(' ').every(t=>norm(x.name+' traffic').includes(t)))return null;
   return rec('traffic-'+x.id,x.name,base+'/'+x.id,{kind:'DVRPC Traffic Counts public layer metadata',access:'Check DVRPC license; no count records retrieved'});
  });
 }else if(cfg.kind==='gnomad'){
  const val=v.toUpperCase();if(exact?!/^ENSG[0-9]{11}$/.test(val):!/^[A-Z][A-Z0-9-]{1,19}$/.test(val))throw Error('rejected');
  const arg=exact?'gene_id':'gene_symbol';
  const d=await get('https://gnomad.broadinstitute.org/api','json',{query:'query FinderGene($value: String!) { gene('+arg+': $value, reference_genome: GRCh38) { gene_id symbol } }',variables:{value:val}});
  if(d?.errors?.length||!d?.data)throw Error('provider_error');
  const g=d.data.gene;if(g&&/^ENSG[0-9]{11}$/.test(g.gene_id||'')&&(exact?g.gene_id===val:g.symbol?.toUpperCase()===val))rows=[rec(g.gene_id,g.symbol,'https://gnomad.broadinstitute.org/gene/'+g.gene_id+'?dataset=gnomad_r4',{kind:'GRCh38 reference gene metadata (exact symbol)',access:'Public gene catalog only; no individual variants or medical interpretation'})];
 }else if(cfg.kind==='trial'){
  const base='https://clinicaltrials.gov/api/v2/studies';
  if(exact&&!/^NCT\d{8}$/.test(v))throw new Error('rejected');
  const data=await get(exact?base+'/'+v:url(base,{'query.spons':cfg.sponsors[0],'query.term':v,pageSize:'10',format:'json'}));
  const trials=exact?(data?[data]:[]):data?.studies;if(!Array.isArray(trials))throw new Error('provider_error');
  rows=trials.map(s=>{const p=s.protocolSection||{},i=p.identificationModule||{},lead=p.sponsorCollaboratorsModule?.leadSponsor?.name;
   if(!cfg.sponsors.some(x=>norm(lead)===norm(x)))return null;
   return rec(i.nctId,i.briefTitle,'https://clinicaltrials.gov/study/'+i.nctId,{sponsor:lead,kind:'Trial registration',access:'Public registry metadata; participant-level data not provided',status:clean(p.statusModule?.overallStatus),resultsPosted:s.hasResults===true})});
 }else if(cfg.kind==='europe'){
  if(exact&&!/^\d{5,10}$/.test(v))throw new Error('rejected');
  const q='AFF:"'+cfg.aff+'" AND '+(exact?'SRC:MED AND EXT_ID:'+v:'('+v.split(' ').filter(Boolean).map(x=>'"'+x.replace(/[^\p{L}\p{N}]/gu,'')+'"').join(' AND ')+')');
  const data=await get(url('https://www.ebi.ac.uk/europepmc/webservices/rest/search',{query:q,format:'json',resultType:'core',pageSize:'10'}));
  if(!Array.isArray(data?.resultList?.result))throw new Error('provider_error');
  rows=data.resultList.result.map(x=>{
   const affiliations=[x.affiliation,...(x.authorList?.author||[]).flatMap(a=>(a.authorAffiliationDetailsList?.authorAffiliation||[]).map(y=>y.affiliation))];
   if(x.source!=='MED'||!x.pmid||!affiliations.some(a=>norm(a).includes(norm(cfg.aff))))return null;
   return rec(x.pmid,x.title,'https://pubmed.ncbi.nlm.nih.gov/'+x.pmid+'/',{kind:'Publication metadata',doi:clean(x.doi),access:x.isOpenAccess==='Y'?'Indexed as open access; verify source':'Metadata only'});});
 }else if(cfg.kind==='cbio'){
  if(exact&&!/^[a-zA-Z0-9_][a-zA-Z0-9_-]{1,100}$/.test(v))throw new Error('rejected');
  const base='https://www.cbioportal.org/api/studies';
  const data=await get(exact?base+'/'+v:url(base,{keyword:v,pageSize:'8',pageNumber:'0',projection:'SUMMARY'}));
  const studies=exact?(data?[data]:[]):data;if(!Array.isArray(studies))throw new Error('provider_error');
  rows=studies.map(s=>s.publicStudy===true&&s.studyId?rec(s.studyId,s.name,'https://www.cbioportal.org/study?id='+encodeURIComponent(s.studyId),{kind:'Public study catalog',access:'Study metadata only; hosted by MSK, not necessarily an MSK study'}):null);
 }else if(cfg.kind==='dataverse'){
  const base='https://dataverse.harvard.edu/api/search';
  if(exact&&!/^doi:10\.\d{4,9}\/[a-zA-Z0-9_.:/-]+$/i.test(v))throw new Error('rejected');
  const d=await get(url(base,{q:exact?'"'+v+'"':v,type:'dataset',subtree:cfg.subtree||'chop',per_page:'10'}));
  if(d?.status!=='OK'||!Array.isArray(d.data?.items))throw new Error('provider_error');
  for(const s of d.data.items){if(s.type!=='dataset'||typeof s.global_id!=='string'||!s.global_id.startsWith('doi:'))continue;
    if(exact&&s.global_id.toLowerCase()!==v.toLowerCase())continue;
    if(exact){const one=await get(url('https://dataverse.harvard.edu/api/datasets/:persistentId/',{persistentId:v}));if(one?.status!=='OK'||!one.data?.latestVersion||'doi:'+one.data.authority+'/'+one.data.identifier!==s.global_id)continue}
    rows.push(rec(s.global_id,s.name,'https://dataverse.harvard.edu/dataset.xhtml?persistentId='+encodeURIComponent(s.global_id),{kind:cfg.subtree?cfg.title+' dataset':'CHOP Dataverse dataset',access:'Public metadata; check file restrictions'}));}
 }else if(cfg.kind==='columbia-datacite'){
  const base='https://api.datacite.org/dois';
  const doi=/^10\.\d{4,9}\/[A-Za-z0-9][A-Za-z0-9._()/-]{1,180}$/;
  if(exact&&(!doi.test(v)||v.includes('..')))throw Error('rejected');
  const terms=v.match(/[\p{L}\p{M}\p{N}]+/gu)||[];
  if(!exact&&(!terms.length||terms.length>20))throw Error('rejected');
  const d=await get(exact?base+'/'+v:url(base,{query:'url:*academiccommons.columbia.edu* AND titles.title:('+terms.map(t=>'"'+t+'"').join(' AND ')+')','page[size]':'3'}));
  const items=exact?(d?.data?[d.data]:[]):d?.data;if(!Array.isArray(items))throw Error('provider_error');
  rows=items.map(hit=>{const a=hit?.attributes??{},id=a.doi;
   if(typeof id!=='string'||!doi.test(id)||id.includes('..')||(a.state!==undefined&&a.state!=='findable'))return null;
   let u;try{u=new URL(a.url);if(u.origin!=='https://academiccommons.columbia.edu'||u.username||u.password||u.search||u.hash||decodeURIComponent(u.pathname).replace(/\/$/,'').toLowerCase()!==('/doi/'+id).toLowerCase())return null}catch{return null}
   return rec(id,a.titles?.[0]?.title,'https://academiccommons.columbia.edu/doi/'+id,{kind:'Columbia Academic Commons DataCite DOI metadata',access:'Check original repository rights; index coverage is partial'});
  });
 }else if(cfg.kind==='datacite'){
  const base='https://api.datacite.org/dois',host=cfg.host||'digitalcommons.rockefeller.edu';if(exact&&!/^10\.\d{4,9}\/[A-Za-z0-9_.:/-]+$/.test(v))throw new Error('rejected');
  const data=await get(exact?base+'/'+encodeURIComponent(v):url(base,{query:'url:*'+host+'* AND titles.title:('+v.split(' ').map(x=>'"'+x.replace(/[^\p{L}\p{N}]/gu,'')+'"').join(' AND ')+')','page[size]':'10'}));
  const items=exact?(data?.data?[data.data]:[]):data?.data;if(!Array.isArray(items))throw new Error('provider_error');
  rows=items.map(i=>{const a=i.attributes||{};let u;try{u=new URL(a.url)}catch{return null}
   if(u.protocol!=='https:'||u.host!==host||u.pathname==='/'||(cfg.pathPrefix&&!u.pathname.startsWith(cfg.pathPrefix))||!a.doi)return null;
   return rec(a.doi,a.titles?.[0]?.title,u.href,{kind:cfg.host?'PhysioNet metadata indexed by DataCite (not direct PhysioNet API)':'Institutional repository DOI metadata',access:'Metadata only; check embargo and license'});});
 }else if(cfg.kind==='oai'){
  const base='https://repository.cshl.edu/cgi/oai2';
  if(exact&&!/^oai:repository\.cshl\.edu:\d+$/.test(v))throw new Error('rejected');
  const d=await get(url(base,exact?{verb:'GetRecord',metadataPrefix:'oai_dc',identifier:v}:{verb:'ListRecords',metadataPrefix:'oai_dc'}),'text');
  if(!d||!/<OAI-PMH\b/i.test(d))throw new Error('provider_error');
  for(const item of chunks(d,'record')){
   const header=chunks(item,'header')[0]||'',id=tags(header,'identifier')[0],title=tags(item,'dc:title')[0];
   if(/<header[^>]+status=['"]deleted/i.test(item)||!/^oai:repository\.cshl\.edu:\d+$/.test(id||'')||!title)continue;
   const meta=norm([title,...tags(item,'dc:subject'),...tags(item,'dc:description')].join(' '));
   if(!exact&&!norm(v).split(' ').every(x=>meta.includes(x)))continue;
   rows.push(rec(id,title,'https://repository.cshl.edu/id/eprint/'+id.split(':').pop()+'/',{kind:'Institutional OAI-PMH record',access:'First OAI-PMH page search only; file access unverified'}));
  }
 }else if(cfg.kind==='geo'){
  if(exact&&!/^GS[EM]\d{3,12}$/.test(v))throw new Error('rejected');
  const original=async accession=>{
   const raw=await get(url('https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi',{acc:accession,targ:'self',form:'text',view:'full'}),'text');
   if(!raw)return null;const bit=accession.startsWith('GSE')?'Series':'Sample';
   const getField=f=>raw.match(new RegExp('^!'+bit+'_'+f+' = (.*)$','mi'))?.[1]?.trim();
   if(getField('geo_accession')!==accession||norm(getField('contact_institute'))!==norm(cfg.aff)||!/^Public/i.test(getField('status')||''))return null;
   return rec(accession,getField('title'),'https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc='+accession,{kind:'Public GEO accession metadata',organization:getField('contact_institute'),access:'Metadata only; access to files varies'});
  };
  if(exact)rows=[await original(v)];
  else{
    const base='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/';
    const d=await get(url(base+'esearch.fcgi',{db:'gds',term:'"'+cfg.aff+'" AND '+v,retmax:'3',retmode:'json',tool:'OpenScholarshipFinder'}));
    if(!Array.isArray(d?.esearchresult?.idlist))throw new Error('provider_error');
    if(d.esearchresult.idlist.length){const s=await get(url(base+'esummary.fcgi',{db:'gds',id:d.esearchresult.idlist.join(','),retmode:'json',tool:'OpenScholarshipFinder'}));
      const ids=s?.result?.uids;if(!Array.isArray(ids))throw new Error('provider_error');
      for(const id of ids){const a=s.result[id]?.accession;if(/^GS[EM]\d+$/.test(a||'')){const record=await original(a);if(record)rows.push(record);if(rows.length>=2)break;}}
    }
   }
 }else throw new Error('rejected');
 rows=uniq(rows);if(exact)rows=rows.filter(x=>x.id.toLowerCase()===v.toLowerCase());return rows;
}
const productTitle=profile=>profile.productTitle??('Finder for '+profile.title);
const profiles=Object.fromEntries(Object.entries(products).filter(([k])=>k!=='genie-publications'));
const versions=['2025-03-26','2025-06-18','2025-11-25','2026-07-28'];
const headers={'cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer'};
const json=(x,status=200)=>Response.json(x,{status,headers});
const rpc=(id,result)=>json({jsonrpc:'2.0',id,result});
const err=(id,code,message)=>json({jsonrpc:'2.0',id,error:{code,message}});
const tools=k=>['search','lookup'].map(name=>({name,description:name==='search'?'Search public keywords in this fixed source scope.':'Verify an exact returned record ID in this same scope.',inputSchema:{type:'object',properties:{[name==='search'?'query':'id']:{type:'string'},...(k==='genie'?{collection:{type:'string',enum:['release','publications'],description:'Official release documentation or public research citations; no restricted patient data.'}}:{})},required:[name==='search'?'query':'id'],additionalProperties:false},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:true}}));
async function bodyJSON(req){if(Number(req.headers.get('content-length')||0)>16000)throw Error('size');const reader=req.body?.getReader();if(!reader)throw Error('body');let n=0,s='',d=new TextDecoder();for(;;){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>16000){await reader.cancel();throw Error('size')}s+=d.decode(value,{stream:true})}return JSON.parse(s+d.decode())}
const sleep=n=>new Promise(r=>setTimeout(r,n));
async function qualified(env,key){
 if(!products[key]?.candidate)return true;
 if(!env.DB)return false;
 try{const row=await env.DB.prepare("SELECT SUM(calls) AS n FROM finder_quality WHERE product=? AND version=? AND channel='declared_registry_qa' AND operation='search' AND outcome='success'").bind(key,version).first();return (row?.n??0)>0}catch{return false}
}
async function execute(env,key,op,value,channel){
 const start=Date.now();let outcome='provider_error',records=[],last=0,limit={},retrievedAt;
 const catalog=products[key].kind==='jkan'?'https://opendataphilly.org/datasets.json':products[key].kind==='genie'?products[key].src:products[key].kind==='esri'?products[key].src+'?f=json':null;
 try{records=await searchOrLookup(products[key],op,value,async(u,m,b)=>{if(last)await sleep(Math.max(0,900-(Date.now()-last)));last=Date.now();if(u!==catalog)return provider(env,u,m,b);const page=await sharedPage(env.DB,u,()=>provider(env,u,m,b));retrievedAt=page.retrievedAt;return page.value});outcome=records.length?'success':'empty'}
 catch(e){outcome=['throttled','filtered','rejected','scope_conflict'].includes(e.message)?e.message:'provider_error';limit=limitDetails(e)}
 try{await env.DB.prepare('INSERT INTO finder_quality(day,product,version,channel,operation,outcome,calls,elapsed_ms) VALUES(?,?,?,?,?,?,1,?) ON CONFLICT(day,product,version,channel,operation,outcome) DO UPDATE SET calls=calls+1,elapsed_ms=elapsed_ms+excluded.elapsed_ms').bind(new Date().toISOString().slice(0,10),key,version,channel,op,outcome,Date.now()-start).run()}catch{return {outcome:'metrics_unavailable',records:[]}}
 return {outcome,records,...limit,...(retrievedAt?{retrievedAt}:{})};
}
export default {async fetch(req,env){
 const u=new URL(req.url),path=u.pathname;
 if(path==='/'&&req.method==='GET'){
  const available=[];for(const pair of Object.entries(profiles)){if(await qualified(env,pair[0]))available.push(pair)}
  const list=available.map(([key,p])=>'<li><strong>'+productTitle(p)+(p.candidate?' (beta)':'')+'</strong> — <a href="'+p.src+'">Source</a> — <code>'+u.origin+'/'+key+'/mcp</code></li>').join('');
  return new Response('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Regional Research Finders</title><style>body{max-width:58rem;margin:auto;padding:1.25rem;font:1rem/1.6 system-ui;color:#173c31}h1{font-size:clamp(1.6rem,5vw,3rem)}li{padding:.5rem}a{color:#175c43}code{overflow-wrap:anywhere}</style><main><h1>Regional Research Finders</h1><p>Connect a compatible MCP client using the public Streamable HTTP endpoint. Search public metadata only. Check original rights and scope; no restricted data or account access.</p><ul>'+list+'</ul><p>Aggregate quality counts only; no queries, account IDs or IP addresses retained by this worker. Whole public catalog pages may be reused for up to seven days. QA is separate; anonymous calls do not establish real users. Provider rate limits are shared. Science History Institute is not yet available.</p></main><footer>The Open Scholarship Framework is a privately funded initiative from John Edward Tordoff, a former lead contributor to the Open Science Framework. Independent of the Center for Open Science (COS). <a href="https://openscholarshipframework.org/about/">About</a> · <a href="https://github.com/Johnetordoff/osf-open/issues">Support</a></footer></html>',{headers:{...headers,'content-type':'text/html; charset=utf-8','content-security-policy':"default-src 'none';style-src 'unsafe-inline';base-uri 'none';frame-ancestors 'none'"}});
 }
 const match=/^\/([a-z0-9-]+)\/mcp$/.exec(path),key=match?.[1];if(!Object.hasOwn(profiles,key??''))return json({error:'not found'},404);
 if(req.headers.get('origin')&&req.headers.get('origin')!==u.origin)return json({error:'forbidden origin'},403);
 if(req.headers.get('x-finder-test')!=='registry-qa'&&!(await qualified(env,key)))return json({error:'candidate not yet qualified'},404);
 if(req.method!=='POST')return new Response(null,{status:405,headers:{...headers,allow:'POST'}});
 if(!/^application\/json(?:;|$)/i.test(req.headers.get('content-type')||''))return json({error:'content type'},415);
 const m=await bodyJSON(req).catch(()=>null);if(!m||Array.isArray(m)||m.jsonrpc!=='2.0'||typeof m.method!=='string')return err(null,-32600,'Invalid request');
 if(!Object.hasOwn(m,'id'))return ['notifications/initialized','notifications/cancelled'].includes(m.method)?new Response(null,{status:202,headers}):err(null,-32600,'Invalid notification');
 if(typeof m.id!=='string'&&!Number.isSafeInteger(m.id))return err(null,-32600,'Invalid request ID');
 if(m.method==='initialize')return rpc(m.id,{protocolVersion:versions.includes(m.params?.protocolVersion)?m.params.protocolVersion:'2025-11-25',capabilities:{tools:{}},serverInfo:{name:'finder-for-'+key,title:productTitle(profiles[key]),version}});
 if(m.method==='server/discover')return rpc(m.id,{supportedVersions:versions,capabilities:{tools:{}}});
 if(m.method==='ping')return rpc(m.id,{});
 if(m.method==='tools/list')return rpc(m.id,{tools:tools(key)});
 if(m.method!=='tools/call')return err(m.id,-32601,'Unknown method');
 const op=m.params?.name,args=m.params?.arguments,field=op==='search'?'query':'id';
 if(!['search','lookup'].includes(op)||!args||Array.isArray(args)||Object.keys(args).some(k=>k!==field&&!(key==='genie'&&k==='collection'))||!(op==='search'?queryOK(args[field]):lookupOK(args[field]))||(args.collection!==undefined&&!['release','publications'].includes(args.collection)))return err(m.id,-32602,'Use public keywords or a verified record ID.');
 const scope=key==='genie'&&args.collection==='publications'?'genie-publications':key;
 if(!env.DB)return err(m.id,-32000,'Service temporarily unavailable');
 const channel=req.headers.get('x-finder-test')==='registry-qa'?'declared_registry_qa':'anonymous_unverified';
 const result=await execute(env,scope,op,args[field],channel);
 return rpc(m.id,{isError:!['success','empty'].includes(result.outcome),content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result});
}};
