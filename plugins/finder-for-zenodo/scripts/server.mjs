import {boundedJSON, fail, makeTool, privateQuery, PublicError, serve, validate} from './runtime.mjs';
import { researchBrief, createRecordCache, refreshOption, draftChangesSchema, prepareDraft, readPair, compareCreators, tex } from "./evidence.mjs";
export {PublicError};

// Zenodo's legacy JSON and InvenioRDM's published record format.
// Treat metadata as untrusted plain text. Never forward arbitrary upstream links.
const list = x => Array.isArray(x) ? x : [];
// Avoid converting arrays or rounded numbers into plausible release identifiers.
const numericId = x => (typeof x === 'string' || Number.isSafeInteger(x)) && /^[1-9]\d{0,14}$/.test(x) ? String(x) : null;
const count = x => {
  if (typeof x === 'string' && /^\d+$/.test(x)) x = Number(x);
  return Number.isSafeInteger(x) && x >= 0 ? x : null;
};
const entities = {amp:'&', apos:"'", quot:'"', nbsp:' ', lt:'<', gt:'>', ndash:'–', mdash:'—', hellip:'…', rsquo:'’', lsquo:'‘', ldquo:'“', rdquo:'”'};
function decodeEntity(match, key) {
  if (key[0] !== '#') return Object.hasOwn(entities,key) ? entities[key] : match;
  const n = key[1] === 'x' ? parseInt(key.slice(2),16) : Number(key.slice(1));
  return n > 0 && n <= 0x10ffff && !(n >= 0xd800 && n <= 0xdfff) ? String.fromCodePoint(n) : ' ';
}

function plain(value, max = 180) {
  if (typeof value !== 'string' && typeof value !== 'number') return null;
  const s = String(value).slice(0, max * 8)
    .replace(/<(script|style)\b[^>]{0,512}>[\s\S]*?(?:<\/\1\s*>|$)/gi,' ')
    .replace(/<!--[\s\S]*?(?:-->|$)|<\/?[a-z][^<>]{0,1024}>/gi,' ')
    .replace(/&(#\d{1,7}|#x[\da-fA-F]{1,6}|[a-z]{2,8});/g, decodeEntity)
    .replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g,' ')
    .replace(/\s+/g,' ').replace(/ +([.,;!?])/g,'$1').trim();
  return s.length > max ? s.slice(0,max-1).replace(/[\ud800-\udbff]$/,'') + '…' : s || null;
}
function label(x) {
  return plain(x?.title?.en ?? x?.title, 120) || plain(x?.id ?? x, 100);
}
function doi(x) {
  if (typeof x !== 'string') return null;
  const d = x.trim().replace(/^(?:doi:\s*|https?:\/\/(?:dx\.)?doi\.org\/)/i,'');
  return /^10\.\d{4,9}\/[-A-Za-z\d._;()/:+]{1,220}$/.test(d) && !d.split('/').some(s=>s === '.' || s === '..') ? d : null;
}
const doiLink = d => d && 'https://doi.org/' + d;
function creator(x) {
  const p = x?.person_or_org || x;
  return plain(p?.name ?? p) || [plain(p?.family_name,90), plain(p?.given_name,80)].filter(Boolean).join(', ');
}
const restrictedFlags = ['embargoed','closed','restricted','metadata-only','metadata_only','private','hidden','unavailable'];
const accessFlag = x => typeof x === 'string' ? x.trim().toLowerCase() : null;
function accessFor(raw, metadata) {
  if (raw.access?.embargo?.active) return 'embargoed';
  const flags = [raw.access?.files, raw.access?.status, metadata.access_right, raw.access_right, raw.access].map(accessFlag);
  const limited = restrictedFlags.find(s => flags.includes(s) || accessFlag(raw.access?.record) === s);
  if (limited) return limited;
  if (raw.files?.enabled === false) return 'metadata-only';
  return flags.some(x=>x === 'public' || x === 'open') ? 'open' : 'unknown';
}
function fileRestricted(item) {
  return item?.hidden === true || item?.restricted === true || item?.access?.hidden === true ||
    item?.access?.embargo?.active === true ||
    [item?.access, item?.access?.files, item?.access?.status, item?.access_right]
      .some(x=>restrictedFlags.includes(accessFlag(x)));
}
function manifest(raw, id, access, detailed) {
  const f = raw.files;
  const visible = access === 'open' && f?.enabled !== false;
  const entries = Array.isArray(f) ? f : f?.entries;
  const items = visible && entries && typeof entries === 'object' ? entries : null;
  const keys = items && !Array.isArray(items) ? Object.keys(items) : null;
  const itemCount = keys?.length ?? items?.length ?? null;
  const fileCount = f?.enabled === false ? 0 : count(f?.count) ?? itemCount;
  if (!detailed) return { fileCount };
  let totalBytes = count(f?.total_bytes) ?? (fileCount === 0 ? 0 : null);
  const files = [];
  let byteSum = 0;
  for (let i=0; i<itemCount; i++) {
    const item = items[keys ? keys[i] : i];
    const size = count(item?.size ?? item?.filesize);
    if (byteSum !== null) byteSum = size === null ? null : count(byteSum + size);
    if (files.length >= 30 || !item || typeof item !== 'object' || Array.isArray(item) || fileRestricted(item)) continue;
    const name = item.key ?? item.filename ?? item.name ?? keys?.[i];
    if (typeof name !== 'string' || !name || name.length > 255
      || name.split('/').some(part => !part || part === '.' || part === '..' || /%(?:2e|2f|5c)/i.test(part))
      || /[\\<>\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ud800-\udfff]/u.test(name)) continue;
    const encoded = name.split('/').map(encodeURIComponent).join('/').replace(/[!'()*]/g, c=>'%'+c.charCodeAt(0).toString(16));
    files.push({name, size, checksum:plain(item.checksum,150),
      url:'https://zenodo.org/records/'+id+'/files/'+encoded+'?download=1'});
  }
  if (items && itemCount === fileCount && totalBytes === null) totalBytes = byteSum;
  return { fileCount, totalBytes, files, filesTruncated:visible && (files.length !== fileCount || (items !== null && files.length !== itemCount)) };
}

export function recordView(raw, detailed = false) {
  const id = numericId(raw?.id ?? raw?.recid);
  if (!id) throw new TypeError('Invalid Zenodo record ID.');
  const m = raw.metadata ?? {};
  const creators = list(m.creators ?? raw.creators);
  const access = accessFor(raw,m);
  const rights = list(m.rights).slice(0,5).map(x=>plain(x?.id,80) || label(x)).filter(Boolean);
  const conceptDoi = doi(raw.conceptdoi) || doi(raw.parent?.pids?.doi?.identifier);
  const thisDoi = doi(raw.doi) || doi(raw.pids?.doi?.identifier) || doi(m.doi);
  const view = {
    id, title:plain(m.title, detailed ? 1000 : 260) || plain(raw.title, detailed ? 1000 : 260),
    creators:creators.slice(0,detailed ? 30 : 5).map(creator).filter(Boolean), creatorCount:Array.isArray(m.creators ?? raw.creators) ? creators.length : null,
    date:plain(m.publication_date, 40) || plain(raw.publication_date, 40),
    type:label(m.resource_type) || plain(m.resource_type?.type ?? m.upload_type,80),
    version:plain(m.version,80),
    doi:thisDoi && thisDoi.toLowerCase() !== conceptDoi?.toLowerCase() ? thisDoi : null,
    url:'https://zenodo.org/records/'+id, access,
    license:plain(m.license?.id,80) || label(m.license) || rights.join(', ') || null,
    description:plain(m.description, detailed ? 3000 : 240) || plain(raw.description, detailed ? 3000 : 240),
    conceptDoi, conceptId:numericId(raw.conceptrecid ?? raw.parent?.id),
    ...manifest(raw,id,access,detailed)
  };
  if (detailed) {
    const tags = [...list(m.keywords).slice(0,30), ...list(m.subjects).slice(0,30)].map(x=>plain(x?.subject ?? x?.term ?? x,100)).filter(Boolean);
    const relation = raw.relations?.version?.[0];
    const latestId = numericId(relation?.last_child?.pid_value);
    Object.assign(view,{
      publisher:plain(m.publisher), keywords:[...new Set(tags)].slice(0,30),
      doiUrl:doiLink(view.doi), conceptDoiUrl:doiLink(conceptDoi),
      latestUrl:latestId ? 'https://zenodo.org/records/'+latestId : raw.links?.latest_html || raw.links?.latest || raw.versions ? view.url+'/latest' : null,
      versionIndex:count(raw.versions?.index) ?? (count(relation?.index) !== null ? Number(relation.index)+1 : null),
      isLatest:typeof raw.versions?.is_latest === 'boolean' ? raw.versions.is_latest : typeof relation?.is_last === 'boolean' ? relation.is_last : null
    });
  }
  return view;
}

const end = text => /[.!?]$/.test(text) ? text : text + '.';
function apaName({name,org}) {
  if (org || !name.includes(',')) return name;
  const [family,given,...rest] = name.split(',').map(x=>x.trim());
  if (!given || rest.length) return name;
  const initials = given.split(/\s+/).map(word=>word.split('-').map(part=>[...part][0]).filter(Boolean).map(c=>c.toUpperCase()+'.').join('-')).join(' ');
  return family+', '+initials;
}

// Cite the version's DOI. A concept DOI can point to different data over time.
export function citation(raw, format='apa', v=recordView(raw,true)) {
  return formatCitation(citationFields(raw,v),format);
}

function citationFields(raw,v) {
  const creators = list(raw.metadata?.creators ?? raw.creators);
  const row = x => ({name:creator(x), org:x?.person_or_org?.type === 'organizational'});
  const rows = creators.slice(0,100).map(row);
  // APA uses the actual final author, including for lists too long to export.
  const last = creators.length > 100 ? row(creators.at(-1)) : rows.at(-1);
  const names = rows.filter(x=>x.name);
  const year = v.date?.match(/^\d{4}/)?.[0];
  const title = v.title || '[Zenodo record '+v.id+']';
  const publisher = v.publisher || 'Zenodo';
  const link = v.doiUrl || v.url;
  const kind = v.type?.toLowerCase() || '';
  return {v,names,last,creatorCount:creators.length,year,title,publisher,link,kind};
}

function formatCitation({v,names,last,creatorCount,year,title,publisher,link,kind},format) {
  if (format === 'apa') {
    const label = kind === 'dataset' ? 'Data set' : kind === 'software' ? 'Computer software' : v.type;
    const shorten = names.length > 20 && last?.name;
    const people = (shorten ? names.slice(0,19) : names).map(apaName);
    const authors = shorten ? people.join(', ')+', … '+apaName(last)
      : people.length > 1 ? people.slice(0,-1).join(', ')+', & '+people.at(-1) : people[0];
    const work = end(title+(v.version ? ' (Version '+v.version+')' : '')+(label ? ' ['+label+']' : ''));
    const date = '('+(year || 'n.d.')+').';
    return [authors ? end(authors)+' '+date+' '+work : work+' '+date,end(publisher),link].join(' ');
  }
  // Avoid producing a silently incomplete export for exceptionally large author lists.
  if (!v.title || !names.length || names.length !== Math.min(creatorCount, 100)) {
    throw new RangeError('The title or creator list is incomplete. Verify the source at '+v.url);
  }
  if (creatorCount > 100) throw new RangeError('Over 100 creators. Download the full citation from '+v.url);
  if (format === 'bibtex') {
    const fields = {
      title:'{'+tex(title)+'}',
      author:names.map(({name,org})=>org || !name.includes(',') ? '{'+tex(name)+'}' : tex(name)).join(' and '),
      year, publisher:tex(publisher), version:v.version && tex(v.version), doi:v.doi && tex(v.doi), url:tex(link)
    };
    const lines = Object.entries(fields).filter(([,value])=>value).map(([key,value])=>'  '+key+' = {'+value+'}');
    return '@misc{zenodo_'+v.id+',\n'+lines.join(',\n')+'\n}';
  }
  if (format === 'ris') {
    const type = ({__proto__:null,dataset:'DATA',software:'COMP','journal article':'JOUR',book:'BOOK',report:'RPRT'})[kind] || 'GEN';
    return ['TY  - '+type,'TI  - '+title,...names.map(({name})=>'AU  - '+name),year && 'PY  - '+year,
      'PB  - '+publisher,v.version && 'ET  - '+v.version,v.doi && 'DO  - '+v.doi,'UR  - '+link,'ER  - '].filter(Boolean).join('\r\n');
  }
  throw new TypeError('Choose apa, bibtex, or ris.');
}

const version = '1.1.0';
const base = 'https://zenodo-finder.johnetordoff.chatgpt.site';
const zenodo = 'https://zenodo.org/api/records';
const ref = {type:'string',maxLength:140,minLength:1,description:'Production Zenodo record number, Zenodo record URL or 10.5281/zenodo.N DOI. Use a specific release for reproducible citations.'};
const choose = values => ({type:'string',enum:values});
export const tools = [
  makeTool('search_zenodo','Search Zenodo','Find public Zenodo research by topic, author or title. Returns compact metadata and links. Use public search terms only, without confidential information.',{
    query:{type:'string',minLength:1,maxLength:200,description:'Plain keywords, author name or title. Search phrases may use double quotes.'},
    type:choose(['dataset','software','publication','poster','presentation','image','video','other']),
    sort:choose(['bestmatch','mostrecent']),
    limit:{type:'integer',minimum:1,maximum:10,default:5},page:{type:'integer',minimum:1,maximum:100,default:1},
    all_versions:{type:'boolean',default:false,description:'Include earlier releases alongside the latest.'}
  },['query']),
  makeTool('inspect_zenodo_record','Check a Zenodo record','Check an exact record’s version, DOI, license, access, citation completeness, and public file manifest with reported checksums. No file contents are read.',{record:ref,refresh:refreshOption},['record']),
  makeTool('cite_zenodo_record','Cite a Zenodo release','Create a version-specific APA-style, BibTeX or RIS citation from published metadata, with a warning if the DOI or authors are absent.',{record:ref,format:choose(['apa','bibtex','ris']),refresh:refreshOption},['record','format']),
  makeTool('research_brief_zenodo','Prepare a Zenodo evidence brief','Return a citation-ready summary, reported access, missing metadata and version checks for a public release. No files are read.',{record:ref,refresh:refreshOption},['record']),
  makeTool('compare_zenodo_records','Compare two Zenodo releases','Compare two public records in the supplied order. Identify a shared version family, changed metadata, and files added, removed or changed based on reported checksums. Does not download the files.',{first:ref,second:ref,refresh:refreshOption},['first','second']),
  makeTool('edit_draft_zenodo','Edit a local Zenodo research draft','Preview citation or note edits without writing to the repository. Return APA-style, BibTeX and RIS drafts when attribution is complete. Preserve the source record and DOI.',{record:ref,changes:draftChangesSchema,refresh:refreshOption},['record','changes'])
];
export function recordId(input){
  const match=input.trim().match(/^(?:(?:https?:\/\/(?:www\.)?zenodo\.org\/(?:api\/)?records?\/)|(?:(?:https?:\/\/(?:dx\.)?doi\.org\/|doi:\s*)?10\.5281\/zenodo\.))?([1-9]\d{0,14})\/?$/i);
  if(!match)fail('Use a numeric Zenodo record ID, a zenodo.org/records/ URL without parameters, or a 10.5281/zenodo.N DOI.');
  return match[1];
}
let resumeAt=0;
function throttle(headers) {
  const ra=headers.get('retry-after'), reset=Number(headers.get('x-ratelimit-reset'));
  const now=Date.now();
  const wait=ra && /^\d+$/.test(ra) ? now+Number(ra)*1000 : Date.parse(ra||'')||0;
  const until=Math.max(wait,Number.isFinite(reset)?reset*1000:0);
  resumeAt=Math.max(resumeAt,until>now?until:now+60000);
}
function checkLimit(){
  if(resumeAt>Date.now())fail('Zenodo rate limit reached. Wait at least '+Math.ceil((resumeAt-Date.now())/1000)+' seconds before trying again.');
}
const headers = {Accept: 'application/json', 'User-Agent': 'FinderForZenodo/'+version+' (+'+base+'/support)'};
// Zenodo usually answers within two seconds but can stall for half a minute.
// Repeat timed-out reads within a common 60-second client limit. Never repeat
// a refusal or an error response.
const waits=[12000,15000,20000];
async function read(url) {
  for(let i=0;;i++){
    try{ return await fetch(url,{method:'GET',redirect:'manual',signal:AbortSignal.timeout(waits[i]),headers}); }
    catch(e){ if(e?.name!=='TimeoutError'||i===waits.length-1)throw e; }
    checkLimit();
  }
}
async function fromZenodo(path) {
  checkLimit();
  let r;
  try{
    r=await read(zenodo+path);
    // Follow only the repository's redirect from a concept to a concrete version.
    if([301,302,303,307,308].includes(r.status)){
      await r.body?.cancel().catch(()=>{});
      if(r.headers.get('x-ratelimit-remaining')==='0'){throttle(r.headers);checkLimit();}
      const location=r.headers.get('location')?.trim();
      const target=location && new URL(location,zenodo+path);
      if(!path.startsWith('/')||!target||target.origin!=='https://zenodo.org'||!/^\/api\/records\/[1-9]\d{0,14}\/?$/.test(target.pathname)||target.search||target.hash||target.username||target.password)
        fail('Zenodo returned a redirect. Use the numeric ID of a specific published version.');
      r=await fetch(target.href,{redirect:'manual',signal:AbortSignal.timeout(9000),headers});
    }
    if(r.status===429||r.status===503||r.headers.get('x-ratelimit-remaining')==='0') throttle(r.headers);
    if(r.status===429||r.status===503)checkLimit();
    if(r.status===404||r.status===410)fail('Zenodo did not find a public record at that ID. Check the version number or use a published record link.');
    if(r.status===400||r.status===422)fail('Zenodo rejected this request. Try simpler keywords or a specific record number.');
    if(r.status===401||r.status===403)fail('Zenodo denied access to the request. No private data was retrieved.');
    if(!r.ok)fail('Zenodo returned HTTP '+r.status+'. Try again later.');
    const data=await boundedJSON(r, 8*1024*1024);
    if(!data||typeof data!=='object')fail('Unexpected Zenodo response. Please try again.');
    return data;
  }catch(e){
    if(e instanceof PublicError)throw e;
    if(e.message==='too large')fail('This record is too large to display. Open it directly in Zenodo.');
    fail(e.name==='TimeoutError'?'Zenodo is responding very slowly right now and timed out. Wait a minute, then try again.':'Zenodo could not be reached or returned an unreadable response. Please try again later.');
  }
}
async function getRecord(id) {
  const raw=await fromZenodo('/'+id);
  const release=numericId(raw.id??raw.recid),concept=numericId(raw.conceptrecid??raw.parent?.id);
  if(!release || !raw.metadata || typeof raw.metadata!=='object' || Array.isArray(raw.metadata) ||
     (release!==id && concept!==id))fail('The returned record did not match the requested Zenodo identifier.');
  return raw;
}
function checks(v,id) {
  const findings=[];
  if(id!==v.id)findings.push('The concept identifier resolved to record '+v.id+'. Use the release DOI or this record link for reproducibility.');
  if(v.isLatest===false)findings.push('A newer version exists. This result describes the requested release.');
  if(!v.doi)findings.push('No release DOI available. Use the exact record URL.');
  else if(v.conceptDoi)findings.push('Cite '+v.doi+' for this release. The family DOI '+v.conceptDoi+' can resolve to a different release later.');
  if(!v.creators.length)findings.push('Creator metadata is missing.');
  else if(v.creatorCount>v.creators.length)findings.push('Only part of the creator list is displayed. Check all names against the source before citing.');
  if(!v.title)findings.push('Title missing.');
  if(!v.date)findings.push('Publication date missing.');
  if(!v.license)findings.push('No license identified. Verify reuse terms with the source.');
  if(v.access!=='open')findings.push('File access is '+v.access+'. Only public metadata was used.');
  if(v.filesTruncated)findings.push('The file list is partial. Check the record for the complete manifest.');
  if(v.files?.some(f=>!f.checksum))findings.push('Some files lack reported checksums.');
  return findings;
}
const brief = v=>({id:v.id,title:v.title,version:v.version,date:v.date,doi:v.doi,conceptDoi:v.conceptDoi,url:v.url,license:v.license,access:v.access,fileCount:v.fileCount});
function diffFiles(a,b) {
  const out={added:[],removed:[],changed:[],matching:[],unknown:[],note:''};
  if([a,b].some(v=>v.access!=='open'||v.filesTruncated||v.files.length!==v.fileCount||new Set(v.files.map(f=>f.name)).size!==v.files.length)){
    out.note='One or both file lists are incomplete or unavailable. No file differences inferred.';
    return out;
  }
  const prior=new Map(a.files.map(f=>[f.name,f])),next=new Map(b.files.map(f=>[f.name,f]));
  const parsed=s=>typeof s==='string'?s.trim().toLowerCase().match(/^([a-z0-9-]+):([a-f0-9]+)$/):null;
  for (const [name,f] of prior){
    const n=next.get(name);
    if(!n){out.removed.push(name);continue}
    const left=parsed(f.checksum), right=parsed(n.checksum);
    if(f.size!=null && n.size!=null && f.size!==n.size)out.changed.push(name);
    else if(!left||!right||left[1]!==right[1])out.unknown.push(name);
    else out[left[2]===right[2]?'matching':'changed'].push(name);
  }
  for(const name of next.keys())if(!prior.has(name))out.added.push(name);
  out.note='Compared by filename, reported byte size and checksum, without downloading files. A rename appears as removal and addition.';
  return out;
}
function compare(a,b){
  const byId = a.conceptId && b.conceptId ? a.conceptId===b.conceptId : null;
  const byDoi = a.conceptDoi && b.conceptDoi ? a.conceptDoi.toLowerCase()===b.conceptDoi.toLowerCase() : null;
  const conflict = byId!==null && byDoi!==null && byId!==byDoi;
  const shared = conflict ? null : byId ?? byDoi;
  const relationship=a.id===b.id?'Both identifiers resolve to the same release.':shared===true?'Same Zenodo version family.':shared===false?'Different Zenodo version families.':'Version relationship unconfirmed.';
  const fields=['title','date','type','creatorCount','publisher','version','doi','license','access','fileCount','totalBytes'];
  const changes=fields.filter(k=>a[k]!==b[k]).map(field=>({field,first:a[field],second:b[field]}));
  const creators=compareCreators(a,b),warnings=[];
  if(creators.status==='different_reported_value')changes.push(creators);
  if(creators.status==='unknown')warnings.push('Creator information is incomplete. Verify the author lists at the source.');
  if(conflict)warnings.push('The concept identifiers and DOIs disagree. Verify each release at the source.');
  return {first:brief(a),second:brief(b),relationship,changes,warnings,files:diffFiles(a,b)};
}
const zenodoCache=createRecordCache();
async function readZenodoRecord(id,refresh=false){
  checkLimit();
  return zenodoCache.get(id,async()=>{
    const raw=await getRecord(id),view=recordView(raw,true),exports={};
    const fields=citationFields(raw,view);
    for(const format of ["apa","bibtex","ris"]){
      try{exports[format]={citation:formatCitation(fields,format)};}
      catch(e){exports[format]={error:e instanceof RangeError?e.message:"Citation metadata could not be prepared."};}
    }
    return {view,exports};
  },refresh);
}
export async function runTool(name,args){
  const t=tools.find(x=>x.name===name);
  if(!t)fail('Unknown tool.');
  return invoke(t,args);
}
async function invoke(tool,args){
  validate(tool,args);
  const {name}=tool;
  if(name==='search_zenodo'){
    const {query,limit=5,page=1,type,sort='bestmatch',all_versions=false}=args;
    const q=query.trim();
    if(privateQuery(q))fail('Use public keywords without credentials, email addresses or URLs. To look up a Zenodo link, use the record tool.');
    const params=new URLSearchParams({q,size:String(limit),page:String(page),sort,all_versions:String(all_versions)});
    if(type)params.set('type',type);
    const data=await fromZenodo('?'+params);
    const hits=data.hits?.hits;
    if(!Array.isArray(hits))fail('Zenodo did not return a usable result list.');
    const rows=hits.slice(0,limit),records=[];
    for(const raw of rows){
      if(!numericId(raw?.id??raw?.recid))continue;
      const view = recordView(raw);
      if (view.title) records.push(view);
    }
    const omittedCount=rows.length-records.length;
    if(omittedCount && !records.length)fail('Zenodo returned no usable record identifiers and titles. Try another page or check the source.');
    const warnings=omittedCount?['Skipped '+omittedCount+' result(s) without a usable release identifier or title.']:[];
    const reported=data.hits.total,total=count(reported?.value??reported);
    const totalRelation=['eq','gte'].includes(reported?.relation)?reported.relation:null;
    // Lower bounds may prove a next page, but cannot establish the last page.
    const exact=totalRelation==='eq'||(totalRelation===null&&typeof reported!=='object');
    const hasMore=data.links?.next || (total!==null && page*limit<total) ? true : total!==null && exact ? false : null;
    return {records,count:records.length,omittedCount,warnings,hasMore,total,totalRelation,page,limit,source:'https://zenodo.org/search?'+params};
  }
  if(name==='compare_zenodo_records'){
    const {first, second, lookup} = await readPair(args, recordId, readZenodoRecord);
    return {...compare(first.view, second.view), lookup};
  }
  let draft;
  if(name==='edit_draft_zenodo'){
    try{draft=prepareDraft(args.changes);}catch{fail('Use public text in editable draft fields only. Remove credentials, signed links and email addresses. DOI, source, access and license are immutable.');}
  }
  const id=recordId(args.record),hit=await readZenodoRecord(id,args.refresh),v=hit.value.view;
  if(name==='inspect_zenodo_record')return {record:v,checks:checks(v,id),lookup:hit.lookup};
  if(name==='research_brief_zenodo')return {...researchBrief(v,"Zenodo"),conceptDoi:v.conceptDoi,checks:checks(v,id),lookup:hit.lookup};
  if(name==='edit_draft_zenodo')return {...draft(v,"Zenodo"),conceptDoi:v.conceptDoi,checks:checks(v,id),lookup:hit.lookup};
  const exported=hit.value.exports[args.format];
  if(exported.error)fail(exported.error);
  return {citation:exported.citation,format:args.format,record:brief(v),checks:checks(v,id),lookup:hit.lookup};
}

if (import.meta.main !== false) await serve({
  serverInfo: {name: 'finder-for-zenodo', version, title: 'Finder for Zenodo'},
  zenodo: true, tools, invoke,
  errorMessage: error => error instanceof PublicError ? error.message :
    'Zenodo returned unexpected metadata. Check the source record directly.'
});
