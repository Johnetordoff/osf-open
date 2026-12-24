import {LimitError,limitDetails,sharedPage,takeSlot} from '../limits.mjs';
const profiles={
 mst:{key:'050',slug:'finder-for-mst-scholars-mine',school:'Missouri University of Science and Technology',host:'scholarsmine.mst.edu',series:'masters_theses',title:'Missouri S&T Masters Theses Finder'},
 unmc:{key:'146',slug:'finder-for-unmc-digital-commons',school:'University of Nebraska Medical Center',host:'digitalcommons.unmc.edu',series:'com_gcba_articles',title:'UNMC Genetics, Cell Biology and Anatomy Articles Finder'},
 und:{key:'154',slug:'finder-for-und-scholarly-commons',school:'University of North Dakota',host:'commons.und.edu',series:'theses',title:'UND Theses and Dissertations Finder'},
 uri:{key:'161',slug:'finder-for-uri-digitalcommons',school:'University of Rhode Island',host:'digitalcommons.uri.edu',series:'theses',title:'URI Open Access Masters Theses Finder'},
 usf:{key:'164',slug:'finder-for-usf-digital-commons',school:'University of South Florida',host:'digitalcommons.usf.edu',series:'etd',title:'USF Tampa Theses and Dissertations Finder'},
 washu:{key:'181',slug:'finder-for-washu-scholarly-repository',school:'Washington University in St Louis',host:'repository.library.washu.edu',series:'etd',title:'WashU Graduate Theses and Dissertations Finder'},
 wayne:{key:'182',slug:'finder-for-wayne-state-digital-commons',school:'Wayne State University',host:'digitalcommons.wayne.edu',series:'oa_dissertations',title:'Wayne State Dissertations Finder'}
};
const version='0.3.0',locales=['en','es','fr','ar','zh','ru'];
const copy={
 en:{search:'Search public titles in one page of the selected collection.',lookup:'Check an exact returned OAI identifier.',limit:'Only one page (up to 100 records) is scanned. More pages may exist. Metadata only; verify the source.',error:'The source is unavailable or the request is invalid. Retry later only if the source allows.',privacy:'Use only public keywords; do not send sensitive data.'},
 es:{search:'Buscar títulos públicos en una página de la colección seleccionada.',lookup:'Comprobar un identificador OAI devuelto.',limit:'Se examina una sola página (hasta 100 registros). Puede haber más páginas. Solo metadatos; verifica la fuente.',error:'La fuente no está disponible o la solicitud no es válida. Reintenta solo si la fuente lo permite.',privacy:'Usa palabras clave públicas, sin datos sensibles.'},
 fr:{search:'Rechercher des titres publics sur une page de la collection choisie.',lookup:'Vérifier un identifiant OAI renvoyé.',limit:'Une seule page (100 notices au maximum) est examinée. D’autres pages peuvent exister. Métadonnées uniquement ; vérifiez la source.',error:'La source est indisponible ou la requête est invalide. Réessayez seulement si la source le permet.',privacy:'Utilisez uniquement des mots-clés publics, sans données sensibles.'},
 ar:{search:'ابحث عن العناوين العامة في صفحة واحدة من المجموعة المحددة.',lookup:'تحقق من معرّف OAI الذي تم إرجاعه.',limit:'يُفحص صفحة واحدة فقط (حتى ١٠٠ سجل). قد توجد صفحات إضافية. بيانات وصفية فقط؛ تحقق من المصدر.',error:'المصدر غير متاح أو الطلب غير صالح. أعد المحاولة فقط إذا سمح المصدر.',privacy:'استخدم كلمات عامة فقط ولا ترسل بيانات حساسة.'},
 zh:{search:'搜索指定馆藏的一页公开标题。',lookup:'核查返回的准确 OAI 标识符。',limit:'仅扫描一页（最多 100 条记录）。可能还有更多页面。仅提供元数据，请核实来源。',error:'来源不可用或请求无效。仅在来源允许时重试。',privacy:'仅使用公开关键词，不要发送敏感数据。'},
 ru:{search:'Поиск открытых заглавий на одной странице выбранной коллекции.',lookup:'Проверка точного идентификатора OAI из результатов.',limit:'Проверяется одна страница (до 100 записей). Могут быть другие страницы. Только метаданные; проверьте источник.',error:'Источник недоступен или запрос недопустим. Повторите позже, если источник разрешает.',privacy:'Используйте только публичные ключевые слова, без конфиденциальных данных.'}
};
const O='http://www.openarchives.org/OAI/2.0/', DC='http://purl.org/dc/elements/1.1/';
const norm=x=>x.normalize('NFKC').replace(/\p{C}/gu,' ').replace(/\s+/g,' ').trim().toLowerCase();
const titleClean=x=>x.replace(/\p{C}/gu,' ').replace(/\s+/g,' ').trim().slice(0,600);
function decode(s){
 return s.replace(/&([^;&\s<]{1,20});/g,(_,v)=>{
 if(v==='amp')return '&';if(v==='lt')return '<';if(v==='gt')return '>';if(v==='quot')return '"';if(v==='apos')return "'";
 if(!/^#(?:x[0-9a-fA-F]+|[0-9]+)$/.test(v))throw Error('invalid_xml');
 const x=v.startsWith('#x')?parseInt(v.slice(2),16):Number(v.slice(1));if(x>0x10ffff||x<9||(x>=0xd800&&x<=0xdfff))throw Error('invalid_xml');return String.fromCodePoint(x);
 });
}
// Parse a bounded, namespace-aware, non-expanding XML subset. Do not accept DTDs/entities.
function parse(xml){
 if(typeof xml!=='string'||xml.length>1800000||/<!DOCTYPE|<!ENTITY/i.test(xml))throw Error('invalid_xml');
 let root=null,n=0,pos=0;const stack=[];
 const pat=/<\?xml\s[\s\S]*?\?>|<!--[\s\S]*?-->|<!\[CDATA\[[\s\S]*?\]\]>|<\/?[A-Za-z_][\w.-]*(?::[\w.-]+)?(?:\s+[^<>]*?)?\s*\/?>|[^<]+/g;
 for(const m of xml.matchAll(pat)){
  if(m.index!==pos)throw Error('invalid_xml');pos+=m[0].length;const s=m[0];
  if(s.startsWith('<?xml')||s.startsWith('<!--'))continue;
  if(s.startsWith('<![CDATA[')){if(!stack.length)throw Error('invalid_xml');stack.at(-1).text+=s.slice(9,-3);continue}
  if(!s.startsWith('<')){if(stack.length)stack.at(-1).text+=decode(s);else if(s.trim())throw Error('invalid_xml');continue}
  const q=s.match(/^<(\/?)([\w.-]+(?::[\w.-]+)?)([\s\S]*?)(\/?)>$/);if(!q)throw Error('invalid_xml');const [,close,name,at,empty]=q;
  if(close){if(at.trim()||empty||stack.pop()?.q!==name)throw Error('invalid_xml');continue}
  if(++n>45000||stack.length>40)throw Error('invalid_xml');
  const ns=Object.create(stack.at(-1)?.ns??null),attrs=Object.create(null);let end=0;
  for(const a of at.matchAll(/\s+([\w.:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)){
   if(at.slice(end,a.index).trim())throw Error('invalid_xml');end=a.index+a[0].length;
   const k=a[1],v=decode(a[2]??a[3]);if(Object.hasOwn(attrs,k))throw Error('invalid_xml');attrs[k]=v;
   if(k==='xmlns')ns['']=v;else if(k.startsWith('xmlns:'))ns[k.slice(6)]=v;
  }
  if(at.slice(end).trim())throw Error('invalid_xml');
  const bits=name.split(':'),pre=bits.length===2?bits[0]:'',local=bits.at(-1);
  if(pre&&ns[pre]===undefined)throw Error('invalid_xml');
  const node={q:name,local,uri:ns[pre]??'',ns,attrs,children:[],text:''};
  if(stack.length)stack.at(-1).children.push(node);else {if(root)throw Error('invalid_xml');root=node}
  if(!empty)stack.push(node);
 }
 if(pos!==xml.length||stack.length||root?.uri!==O||root.local!=='OAI-PMH')throw Error('invalid_xml');
 return root;
}
const kids=(x,ns,tag)=>x?.children.filter(y=>y.uri===ns&&y.local===tag)??[];
const one=(x,ns,tag)=>kids(x,ns,tag)[0];
const data=(x,ns,tag)=>one(x,ns,tag)?.text??'';
function scoped(c,id){return typeof id==='string'&&id.startsWith('oai:'+c.host+':'+c.series+'-')&&/^\d{1,12}$/.test(id.slice(('oai:'+c.host+':'+c.series+'-').length))}
function record(c,r){
 const h=one(r,O,'header'),m=one(r,O,'metadata');if(!h||!m||h.attrs.status==='deleted')return null;
 const id=data(h,O,'identifier');if(!scoped(c,id))return null;
 // Both identifier and canonical item path independently bind this exact series.
 const sets=kids(h,O,'setSpec').map(y=>y.text);if(sets.length&&!sets.includes('publication:'+c.series))return null;
 const d=m.children.find(x=>x.uri==='http://www.openarchives.org/OAI/2.0/oai_dc/'&&x.local==='dc');
 if(!d)return null;
 const title=titleClean(data(d,DC,'title'));if(!title)return null;let uri;
 for(const y of kids(d,DC,'identifier'))try{const u=new URL(y.text.trim());if(u.protocol==='https:'&&u.hostname===c.host&&!u.username&&!u.password&&!u.port&&!u.search&&!u.hash&&new RegExp('^/'+c.series+'/[0-9]{1,12}/?$').test(u.pathname)){uri=u.href.replace(/\/$/,'');break}}catch{}
 return uri?{id,title,url:uri,source:c.school,collection:c.series,access:'Public metadata only; confirm access and terms at original source.'}:null;
}
// The page is the same for every search, so one download serves them all.
async function collectionPage(c,get,token){
 const p=new URLSearchParams(token?{verb:'ListRecords',resumptionToken:token}:{verb:'ListRecords',metadataPrefix:'oai_dc',set:'publication:'+c.series});
 const root=parse(await get('https://'+c.host+'/do/oai/?'+p)),err=one(root,O,'error');
 if(err){if(err.attrs.code==='noRecordsMatch')return {rows:[],scanned:0,next:null};throw Error('provider_error')}
 const list=one(root,O,'ListRecords');if(!list)throw Error('invalid_xml');
 const entries=kids(list,O,'record');if(entries.length>100)throw Error('invalid_xml');
 const t=data(list,O,'resumptionToken').trim();if(t.length>1600||/\p{C}/u.test(t))throw Error('invalid_xml');
 return {rows:unique(entries.map(x=>record(c,x)).filter(Boolean)),scanned:entries.length,next:t||null};
}
function unique(rows){const seen=new Map;for(const r of rows){if(seen.has(r.id)&&seen.get(r.id).title!==r.title)throw Error('scope_conflict');seen.set(r.id,r)}return [...seen.values()]}
async function search(c,value,get,DB,token){
 const {value:page,retrievedAt}=await sharedPage(DB,c.host+' '+c.series+' '+(token??''),()=>collectionPage(c,get,token));
 const terms=norm(value).split(' ');
 return {rows:page.rows.filter(x=>terms.every(t=>norm(x.title).includes(t))).slice(0,5),scanned:page.scanned,next:page.next,retrievedAt};
}
async function lookup(c,id,get){
 const root=parse(await get('https://'+c.host+'/do/oai/?'+new URLSearchParams({verb:'GetRecord',metadataPrefix:'oai_dc',identifier:id})));
 if(one(root,O,'error'))throw Error(one(root,O,'error').attrs.code==='idDoesNotExist'?'filtered':'provider_error');
 const entries=kids(one(root,O,'GetRecord'),O,'record');if(entries.length!==1)throw Error('invalid_xml');
 const rows=entries.map(x=>record(c,x)).filter(x=>x?.id===id);if(rows.length!==1)throw Error('filtered');
 return {rows,scanned:1,next:null};
}
const validQuery=x=>typeof x==='string'&&x.trim()===x&&/^[\p{L}\p{M}\p{N}][\p{L}\p{M}\p{N} ,.'’&-]{1,79}$/u.test(x)&&!/(?:password|secret|api.key|bearer|token|private key|(?:\d[ -]*){7,})/i.test(x);
const ok=(id,result)=>Response.json({jsonrpc:'2.0',id,result},{headers:{'cache-control':'no-store'}});
const bad=(id,code,message)=>Response.json({jsonrpc:'2.0',id,error:{code,message}},{headers:{'cache-control':'no-store'}});
async function get(c,env,url){
 const u=new URL(url);if(u.protocol!=='https:'||u.host!==c.host||u.pathname!=='/do/oai/'||u.username||u.password||u.hash)throw Error('scope');
 // All collections share one modest Digital Commons budget.
 await takeSlot(env.DB,{source:c.host,holds:[c.host,'digitalcommons'],scope:'site',spacing:2200,perSource:10,perSite:60});
 const now=Date.now();
 const res=await fetch(u,{redirect:'manual',signal:AbortSignal.timeout(15000),headers:{Accept:'application/xml,text/xml','User-Agent':'OpenScholarship-Finder/0.1 (+https://github.com/Johnetordoff/osf-open)'}});
 if([401,403,429,503].includes(res.status)){
 const h=res.headers.get('retry-after')??'',until=Math.max(now+3600000,/^\d+$/.test(h)?now+Number(h)*1000:Date.parse(h)||0);
 for(const src of res.status===429||res.status===503?[c.host,'digitalcommons']:[c.host])await env.DB.prepare('INSERT INTO provider_hold VALUES (?,?) ON CONFLICT(source) DO UPDATE SET until_ms=max(until_ms,excluded.until_ms)').bind(src,until).run();
 await res.body?.cancel();throw new LimitError('provider_hold',until)
 }
 if(!res.ok||!res.body){await res.body?.cancel();throw Error('provider_error')}
 const reader=res.body.getReader(),d=new TextDecoder();let body='',bytes=0;
 for(;;){const {value,done}=await reader.read();if(done)break;if((bytes+=value.byteLength)>1800000){await reader.cancel();throw Error('provider_error')}body+=d.decode(value,{stream:true})}return body+d.decode()
}
const finders=Object.fromEntries(Object.entries(profiles).map(([key,cfg])=>{
 const tool=(name)=>({name,description:name==='search'?'Scan at most one OAI metadata page (100 records) of '+cfg.title+' for matching public titles. Not a complete collection search. No full text.':'Check an exact returned OAI identifier within '+cfg.title+'; metadata only.',inputSchema:{type:'object',properties:{[name==='search'?'query':'id']:{type:'string',minLength:2,maxLength:name==='search'?80:200},locale:{type:'string',enum:locales,default:'en'},...(name==='search'?{continuation:{type:'string',maxLength:36}}:{})},required:[name==='search'?'query':'id'],additionalProperties:false},annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:true,idempotentHint:true}});
 return [key,{cfg,tools:[tool('search'),tool('lookup')],ok,bad,run:async(params,env,id,req)=>{
 const op=params.name,a=params.arguments??{},locale=a.locale??'en',channel=req.headers.get('x-finder-test')==='registry-qa'?'declared_registry_qa':'anonymous_unverified',start=Date.now();let outcome='rejected',result,isError=true;
 try{
 if(!locales.includes(locale)||!['search','lookup'].includes(op)||Object.keys(a).some(k=>!(op==='search'?['query','locale','continuation']:['id','locale']).includes(k))||!(op==='search'?validQuery(a.query):scoped(cfg,a.id)))throw Error('input');
 let token=null;if(a.continuation!==undefined){if(!/^[\da-f-]{36}$/.test(a.continuation))throw Error('input');const x=await env.DB.prepare('SELECT token FROM continuation WHERE handle=? AND source=? AND expires_ms>?').bind(a.continuation,key,Date.now()).first();if(!x)throw Error('input');token=x.token}
 const read=url=>get(cfg,env,url),data=op==='search'?await search(cfg,a.query,read,env.DB,token):await lookup(cfg,a.id,read);let continuation=null;
 if(data.next&&op==='search'){continuation=crypto.randomUUID();await env.DB.prepare('DELETE FROM continuation WHERE expires_ms<=?').bind(Date.now()).run();await env.DB.prepare('INSERT INTO continuation VALUES(?,?,?,?)').bind(continuation,key,data.next,Date.now()+900000).run()}
 outcome=data.rows.length?'success':'empty';isError=false;result={locale,source:cfg.title,collection:cfg.series,searchScope:'bounded_single_page_titles',scanned:data.scanned,count:data.rows.length,records:data.rows,continuation,...(data.retrievedAt?{retrievedAt:data.retrievedAt}:{}),notice:copy[locale].limit,privacy:copy[locale].privacy};
 }catch(e){outcome=['throttled','filtered','input'].includes(e?.message)?e.message:'provider_error';result={locale:locales.includes(locale)?locale:'en',status:outcome,records:[],...limitDetails(e),notice:copy[locales.includes(locale)?locale:'en'].error}}
 try{await env.DB.prepare('INSERT INTO finder_quality VALUES (?,?,?,?,?,?,1,?) ON CONFLICT(day,product,version,channel,operation,outcome) DO UPDATE SET calls=calls+1,elapsed_ms=elapsed_ms+excluded.elapsed_ms').bind(new Date().toISOString().slice(0,10),cfg.slug,version,channel,op,outcome,Date.now()-start).run()}catch{return bad(id,-32000,'Service temporarily unavailable')}
 return ok(id,{isError,content:[{type:'text',text:JSON.stringify(result)}],structuredContent:result})
 }}]
}));
export {finders};
