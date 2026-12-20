// Public, repository-specific adapters; narrow metadata scopes pending live QA.
const arr=v=>{if(!Array.isArray(v))throw Error('schema');return v;};
const obj=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
export function createNextProfiles({clean:str,titled}){
const url=(base,params={})=>{const u=new URL(base);for(const [k,v] of Object.entries(params))u.searchParams.set(k,String(v));return u;};
const record=(id,title,re,href,fields={})=>{if(typeof id!=='string'||!re.test(id)||!str(title))throw Error('schema');return {id,title:str(title),url:href,license:null,access:'public metadata; downstream access not verified',...fields};};
// Verify directory entries independently. Count invalid rows before filtering
// so an unrelated malformed entry cannot hide matches or change page offsets.
function localSearch(items,map,q,n,p){
  const rows=[],seen=new Set(),term=q.toLowerCase();
  let matches=0;
  for(const raw of items){
    let r;
    try{r=map(raw);}
    catch(e){if(e.message==='schema'||e.message==='unavailable')continue;throw e;}
    if(seen.has(r.id))continue;
    seen.add(r.id);
    if(![r.id,r.title,r.state].some(v=>typeof v==='string'&&v.toLowerCase().includes(term)))continue;
    matches++;
    if(matches>(p-1)*n && matches<=p*n)rows.push(r);
  }
  if(items.length&&!seen.size)throw Error('schema');
  return {rows,skippedCatalogCount:items.length-seen.size,hasMore:matches>p*n};
}
const EPA='https://data.epa.gov/dmapservice/tri.tri_facility';
const EPA_ID=/^[A-Z0-9]{15}$/;
const epaRow=r=>{if(!obj(r))throw Error('schema');const x=Object.fromEntries(Object.entries(r).map(([k,v])=>[k.toLowerCase(),v]));
  const id=x.tri_facility_id;titled(x,id,EPA_ID,str(x.facility_name));
  return record(id,x.facility_name,EPA_ID,EPA+'/tri_facility_id/equals/'+id+'/1:2/json',{city:str(x.city_name,100),state:str(x.state_abbr,30),access:'TRI facility directory metadata, not a risk assessment or release quantities'});};
const NOAA='https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations';
const NOAA_ID=/^\d{7}$/;
const noaaRow=r=>{titled(r,r?.id,NOAA_ID,str(r?.name));return record(r?.id,r?.name,NOAA_ID,'https://tidesandcurrents.noaa.gov/stationhome.html?id='+r?.id,{state:str(r?.state,50),access:'CO-OPS water-level station metadata; measurements not retrieved'});};
const BLM='https://gis.blm.gov/natl/rest/services';
const SEG='[A-Za-z0-9_-]{1,60}';
const FOLDER=new RegExp('^'+SEG+'$');
const BLM_ID=new RegExp('^'+SEG+'(?:/'+SEG+'/(?:MapServer|FeatureServer|ImageServer))?$');
const blmFolder=id=>record(id,id,FOLDER,BLM+'/'+id,{type:'National GIS service folder'});
const blmExact=(d,id)=>{
  if(!obj(d)||d.error)throw Error('schema');
  if(FOLDER.test(id)){
    const services=arr(d.services).map(s=>{const sid=s?.name+'/'+s?.type;if(!BLM_ID.test(sid)||!sid.startsWith(id+'/'))throw Error('schema');return {id:sid,url:BLM+'/'+sid};});
    return [{...blmFolder(id),services:services.slice(0,30),serviceCount:services.length}];
  }
  if(!Array.isArray(d.layers)&&!Array.isArray(d.fields)&&typeof d.serviceDescription!=='string')throw Error('schema');
  return [record(id,str(d.mapName)||id,BLM_ID,BLM+'/'+id,{type:'GIS service metadata',summary:str(d.serviceDescription||d.description,1000),layers:Array.isArray(d.layers)?d.layers.slice(0,20).map(l=>({id:Number.isSafeInteger(l?.id)?l.id:null,name:str(l?.name)})):[]})];
};
const BLS='https://api.bls.gov/publicAPI/v2';
const BLS_ID=/^(?:survey:[A-Z0-9]{2,3}|[A-Z][A-Z0-9]{4,49})$/;
const blsOK=d=>{if(d?.status!=='REQUEST_SUCCEEDED'||!obj(d.Results))throw Error('schema');return d.Results;};
const surveyRow=r=>{
  if(typeof r?.survey_abbreviation!=='string')throw Error('schema');
  const id='survey:'+r.survey_abbreviation;
  titled(r,id,BLS_ID,str(r.survey_name));
  return record(id,r.survey_name,BLS_ID,BLS+'/surveys/'+r.survey_abbreviation,{type:'BLS survey; use a documented series ID for observations'});
};
const blsExact=(d,id)=>{
  const v=blsOK(d);
  if(id.startsWith('survey:'))return arr(v.survey).map(surveyRow);
  return arr(v.series).map(s=>record(s?.seriesID,s?.seriesID,BLS_ID,BLS+'/timeseries/data/'+s?.seriesID,{type:'BLS time series; units not inferred',observations:arr(s.data).slice(0,12).map(x=>({year:str(x.year,4),period:str(x.period,12),periodName:str(x.periodName,40),value:str(x.value,50),footnotes:Array.isArray(x.footnotes)?x.footnotes.slice(0,5).map(f=>str(f?.text,200)).filter(Boolean):[]}))}));
};
const DC='https://api.datacite.org/dois';
function datacite(title,prefix,host,slug){
  const pattern=new RegExp('^'+prefix.replace('.','\\.')+'/'+slug+'[a-z0-9][a-z0-9._-]{0,79}$');
  const allowed=r=>{
    if(r?.type!=='dois'||r?.attributes?.state!=='findable'||typeof r.id!=='string'||!pattern.test(r.id.toLowerCase())||
      typeof r.attributes.doi!=='string'||r.id.toLowerCase()!==r.attributes.doi.toLowerCase()||typeof r.attributes.url!=='string')throw Error('schema');
    let u;try{u=new URL(r.attributes.url);}catch{throw Error('schema');}
    if(u.origin!=='https://'+host||u.username||u.password)throw Error('schema');
    titled(r,r.id.toLowerCase(),pattern,str(r.attributes.titles?.[0]?.title));
    titled(r.attributes,r.id.toLowerCase(),pattern,str(r.attributes.titles?.[0]?.title));
    return r;
  };
  const map=r=>{const a=allowed(r).attributes,id=r.id.toLowerCase();return record(id,a.titles?.[0]?.title,pattern,'https://doi.org/'+id,{doi:id,version:str(a.version,80),publisher:str(a.publisher,100),published:Number.isInteger(a.publicationYear)?a.publicationYear:null,license:str(a.rightsList?.[0]?.rightsIdentifier||a.rightsList?.[0]?.rights,120),access:'findable DataCite metadata; dataset access not verified'});};
  return {title,origin:new URL(DC).origin,pattern,normalizeID:id=>typeof id==='string'?id.toLowerCase():id,
    searchURL:(q,n,p)=>url(DC,{prefix,query:q,'page[size]':n,'page[number]':p,'disable-facets':true}),recordURL:id=>url(DC+'/'+id),rows:d=>arr(d?.data),recordRows:d=>obj(d?.data)?[d.data]:arr(d?.data),map,help:'repository-scoped DOI (case-insensitive)'};
}
return {
  epa:{title:'EPA TRI',origin:new URL(EPA).origin,pattern:EPA_ID,
    searchURL:(q,n,p)=>{if(!/^[A-Za-z0-9][A-Za-z0-9 '\-]{0,79}$/.test(q))throw Error('invalid');return url(EPA+'/facility_name/contains/'+encodeURIComponent(q.toUpperCase())+'/sort/tri_facility_id:asc/'+((p-1)*n+1)+':'+(p*n)+'/json');},
    recordURL:id=>url(EPA+'/tri_facility_id/equals/'+id+'/1:2/json'),rows:arr,map:epaRow,help:'15-character uppercase TRI facility ID',searchHelp:'Search facility names in the EPA TRI directory.'},
  noaa:{title:'NOAA CO-OPS',origin:new URL(NOAA).origin,pattern:NOAA_ID,
    searchURL:()=>url(NOAA+'.json',{type:'waterlevels'}),recordURL:id=>url(NOAA+'/'+id+'.json'),
    searchRows:(d,q,n,p)=>localSearch(arr(d?.stations),noaaRow,q,n,p),recordRows:d=>arr(d?.stations).map(noaaRow),map:x=>x,help:'seven-digit CO-OPS station ID',searchHelp:'Search water-level station names, IDs or states; station metadata only.'},
  blm:{title:'BLM National GIS',origin:new URL(BLM).origin,pattern:BLM_ID,
    searchURL:()=>url(BLM,{f:'json'}),recordURL:id=>url(BLM+'/'+id,{f:'json'}),
    searchRows:(d,q,n,p)=>localSearch(arr(d?.folders),blmFolder,q,n,p),
    recordRows:blmExact,map:x=>x,help:'GIS folder or folder/service/MapServer, FeatureServer or ImageServer',searchHelp:'Search National GIS directory folder names; exact folder records list services.'},
  bls:{title:'BLS',origin:new URL(BLS).origin,pattern:BLS_ID,
    searchURL:()=>url(BLS+'/surveys'),recordURL:id=>url(BLS+(id.startsWith('survey:')?'/surveys/'+id.slice(7):'/timeseries/data/'+id)),
    searchRows:(d,q,n,p)=>localSearch(arr(blsOK(d).survey),surveyRow,q,n,p),recordRows:blsExact,map:x=>x,help:'survey:XX or uppercase BLS series ID',searchHelp:'Search the survey catalog by survey name or abbreviation; exact series records include up to 12 observations.'},
  smithsonian:datacite('Smithsonian Research Data','10.25573','smithsonian.figshare.com','data\\.'),
  crick:datacite('Francis Crick Institute','10.25418','crick.figshare.com','crick\\.'),
  janelia:datacite('Janelia Research Campus','10.25378','janelia.figshare.com','janelia\\.'),
  usda:datacite('USDA Ag Data Commons','10.15482','agdatacommons.nal.usda.gov','usda\\.adc/')
};
}
