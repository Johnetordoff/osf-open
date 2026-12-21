import {runBatch} from './runner.mjs';
import {reportHTML,reportJSON} from './report.mjs';
const $=id=>document.getElementById(id);
const keys=['text','source','primary','secondary','sample','analysis'];
const en=Object.fromEntries([...document.querySelectorAll('[data-i]')].map(el=>[el.dataset.i,el.textContent]));
Object.assign(en,{text:'excerpt',source:'source or page',primary:'primary outcome',secondary:'secondary outcome',sample:'sample size',analysis:'statistical method',
  plan:'Planned',report:'Reported',match:'Match',missing:'Insufficient evidence',different:'Difference to review',uncertain:'Check manually',reviewed:'Screened',blocked:'On hold',error:'Could not verify',working:'Reviewing',done:'Cases processed',ok:'Screened',held:'On hold',fail:'Errors',no:'No excerpt',invalid:'Check that the file or text is a JSON array of 1–50 cases, up to 2 MB.',gap:'Calendar days from registration to preprint',doi:'DOI',refsTitle:'Repository checks',notes:'',load:'Load the example in a new form? This replaces current inputs.',cancelled:'Stopped. Processed cases remain below.'});
const es={publish:'Elegir un destino de publicación',eyebrow:'Revisión de estudios', title:'Compara el plan con el artículo',intro:'Revisa resultados, tamaño de la muestra y métodos estadísticos. Verifica fuentes y descarga un informe con citas.',single:'Un estudio',multiple:'Varios estudios',sources:'Usa registros públicos de OSF o tus propios extractos',registration:'ID de registro',preprint:'ID y versión del preprint',real:'Usar ejemplo público',demo:'Usar extractos de ejemplo',lock:'Solo se envían identificadores públicos. Sin enlace explícito se suspende la comparación. Deja ambos campos vacíos para trabajar solo con extractos.',evidence:'Extractos del plan y del artículo',local:'El texto permanece en tu dispositivo. Cada extracto sustituye el texto público correspondiente. La extracción automática reconoce etiquetas en inglés. Puedes completar los campos en cualquier idioma.',manual:'Especificar resultados, tamaños y métodos',priority:'Estos datos tienen prioridad. Usa las mismas unidades y población.',finder:'Verificar registros con Finder',finderHelp:'Hasta cinco referencias públicas, una por línea. Por defecto se compara el DOI del preprint. Para verificar datos, introduce el DOI esperado.',refs:'Referencias de Finder',expected:'DOI esperado (opcional)',batchHelp:'Carga un archivo JSON de 1 a 50 estudios (2 MB en total). Los errores se aíslan y se reutilizan los identificadores repetidos.',template:'Cargar dos ejemplos',saveTemplate:'Descargar plantilla',file:'Elegir archivo JSON local',cases:'Estudios',go:'Revisar',clear:'Borrar',stop:'Parar después de este estudio',warn:'Comprueba los textos originales. Las diferencias pueden reflejar cambios legítimos o de redacción. No se determina el cumplimiento ni la conducta.',html:'Descargar informe HTML',json:'Descargar JSON',print:'Imprimir / PDF',redact:'El informe incluye extractos y citas. Elimina la información sensible antes de compartirlo.',text:'extracto',source:'fuente o página',primary:'resultado primario',secondary:'resultado secundario',sample:'tamaño de la muestra',analysis:'método estadístico',plan:'Plan',report:'Artículo',match:'Coincidencia',missing:'Faltan datos',different:'Revisar diferencia',uncertain:'Revisión manual',reviewed:'Revisado',blocked:'Pendiente',error:'Sin verificar',working:'Revisando',done:'Estudios procesados',ok:'Revisados',held:'Pendientes',fail:'Errores',no:'Sin extracto',invalid:'Revisa el formato JSON (lista de 1 a 50 estudios, máximo 2 MB).',gap:'Días entre registro y preprint',doi:'DOI',refsTitle:'Verificación de repositorios',notes:'Las observaciones automáticas y los informes se generan en inglés.',load:'¿Reemplazar los datos actuales con el ejemplo?',cancelled:'Proceso interrumpido.'};
let t=en, results=[], multi=false, control, destinations=[];
const pickers=new WeakMap();
function addGateway(article,row,index) {
  const box=element(article,'details','','gw-entry');
  const summary=element(box,'summary',t===es?'Preparar el envío de este estudio':'Prepare for this study');
  const intro=element(box,'p','','note'), panel=element(box,'div');
  const previous=pickers.get(row);
  box.ontoggle=async()=>{
    if(!box.open || panel.childElementCount || panel.hasAttribute('aria-busy'))return;
    panel.setAttribute('aria-busy','true');
    try{
      const {mountGateway,institutions,locales}=await import('./gateway.mjs');
      if(!box.isConnected)return;
      const labels=t===es?locales.es:locales.en;
      summary.textContent=labels.forStudy;
      intro.textContent=labels.intro;
      const prior=previous?.snapshot();
      const picker=mountGateway(panel,{institutions,labels,prior,
        title:row.pair?.preprint?.title||row.label,initial:prior?.id??destinations[index]});
      pickers.set(row,picker);
    }catch{
      intro.textContent=t===es?'No se pudo cargar el directorio. La revisión sigue disponible.':'The directory could not be loaded. Your review is still available.';
    }finally{panel.removeAttribute('aria-busy');}
  };
  if(previous)box.open=true;
}
const element=(parent,tag,text='',cls='')=>{
  const e=document.createElement(tag);e.textContent=text;e.className=cls;e.dir='auto';parent.append(e);return e;
};
const example=[{label:'Synthetic reading study',plan:{source:'Protocol, p. 2',text:'Primary outcome: Accuracy. Secondary outcome: Speed. Sample size: 120. Statistical analysis: Linear regression.'},report:{source:'Report, p. 4',text:'Primary outcome: Speed. Secondary outcome: Accuracy. Sample size: 105. Statistical analysis: Logistic regression.'}},
{label:'Synthetic second study',plan:{primary:'Score at week 4',sample:80},report:{primary:'Score at week 4',sample:80}}];
for(const key of keys) for(const side of ['plan','report']){
  const label=element($(key==='text'||key==='source'?'excerpts':'fields'),'label');
  const id=side+'-'+key;
  element(label,'span').id='label-'+id;
  const field=element(label,key==='text'?'textarea':'input');field.id=id;
  field.autocomplete='off';field.spellcheck=false;field.maxLength=key==='text'?75000:key==='source'?320:4000;
  if(key==='text')field.placeholder=example[0][side].text;
}
function setLanguage(){
  document.documentElement.lang=$('language').value;t=$('language').value==='es'?es:en;
  for(const e of document.querySelectorAll('[data-i]'))e.textContent=t[e.dataset.i];
  for(const key of keys)for(const side of ['plan','report'])$('label-'+side+'-'+key).textContent=t[side]+' · '+t[key];
  if(results.length)show();
}
$('language').value=navigator.language?.startsWith('es')?'es':'en';$('language').onchange=setLanguage;setLanguage();
const resetResults=()=>{results=[];destinations=[];$('results').replaceChildren();$('output').hidden=true;$('status').textContent='';};
function mode(m){multi=m;$('one').setAttribute('aria-pressed',!m);$('many').setAttribute('aria-pressed',m);$('multi').hidden=!m;$('solo').hidden=m;resetResults();}
$('one').onclick=()=>mode(false);$('many').onclick=()=>mode(true);
$('controls').oninput=resetResults;
function clear() {for(const el of document.querySelectorAll('input,textarea'))el.value='';resetResults();}
$('clear').onclick=clear;
function load(demo){
  if([...document.querySelectorAll('#solo input,#solo textarea')].some(e=>e.value) && !confirm(t.load))return;
  for(const el of document.querySelectorAll('#solo input,#solo textarea'))el.value='';
  resetResults();$('textpanel').open=demo;$('finder').open=!demo;
  if (demo) for(const side of ['plan','report'])for(const k of ['text','source'])$(side+'-'+k).value=example[0][side][k];
  else {$('registration').value='h79ws';$('preprint').value='kqxy8_v1';$('refs').value='crossref:10.31235/osf.io/kqxy8_v1';}
}
$('real').onclick=()=>load(false);$('demo').onclick=()=>load(true);
$('template').onclick=()=>{if($('batch').value && !confirm(t.load))return;resetResults();$('batch').value=JSON.stringify(example,null,2);$('file').value='';};
$('file').onchange=async()=>{resetResults();const f=$('file').files[0];if(!f)return;$('batch').value='';if(f.size>2000000){$('status').textContent=t.invalid;return;}$('batch').value=await f.text();};
function download(body,ext,name='study-ledger-review'){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([body],{type:ext==='json'?'application/json':'text/html;charset=utf-8'}));
  link.download=name+'.'+ext;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),60000);
}
$('saveTemplate').onclick=()=>download(JSON.stringify(example,null,2),'json','study-ledger-cases');
$('html').onclick=()=>download(reportHTML(results),'html');
$('json').onclick=()=>download(reportJSON(results),'json');$('print').onclick=()=>window.print();
const input=s=>Object.fromEntries(keys.map(k=>[k,$(s+'-'+k).value]));
async function readPublic(args){
  const r=await fetch('/review/public',{method:'POST',credentials:'omit',redirect:'error',headers:{'content-type':'application/json'},body:JSON.stringify(args),signal:AbortSignal.timeout(30000)});
  if(!r.ok)throw Object.assign(Error(),{status:r.status});
  return r.json();
}
function cite(parent,record){
  const p=element(parent,'p');
  const url=new URL(record.url);
  if(url.protocol==='https:' && ['osf.io','doi.org','zenodo.org','api.figshare.com'].includes(url.hostname)){
    const a=element(p,'a',record.title||record.id);a.href=url.href;a.rel='noreferrer noopener';a.target='_blank';
  }else element(p,'b',record.title||record.id);
  element(p,'div',[record.source,record.id,record.version,(record.date_registered||record.date_published||'').slice(0,10),record.doi].filter(Boolean).join(' · '),'sub');
}
function show(){
  const counts=k=>results.filter(r=>r.status===k).length;
  const list=$('results');list.replaceChildren();$('output').hidden=false;
  $('headline').textContent=t.done+' · '+results.length+'   /   '+t.ok+' '+counts('reviewed')+' · '+t.held+' '+counts('blocked')+' · '+t.fail+' '+counts('error');
  if(t.notes)element(list,'p',t.notes,'sub');
  for(const [index,row] of results.entries()){
    const a=element(list,'article');element(a,'h2',row.label);
    element(a,'span',t[row.status],'badge '+row.status);element(a,'p',row.note);
    if(row.status==='reviewed')addGateway(a,row,index);
    if(row.pair){
      const p=row.pair;cite(a,p.registration);cite(a,p.preprint);
      if(p.publication_minus_registration_days!=null)element(a,'p',t.gap+' · '+p.publication_minus_registration_days);
      for(const gap of p.evidence_gaps)element(a,'p',gap,'note');
    }
    for(const c of row.comparisons){
      const s=element(a,'section');const h=element(s,'div','','row');
      element(h,'b',t[c.key].slice(0,1).toUpperCase()+t[c.key].slice(1));element(h,'span',t[c.status],'badge '+c.status);
      const dl=element(s,'dl');
      for(const [k,v] of [['plan',c.planned],['report',c.reported]]){
        const block=element(dl,'div');element(block,'dt',t[k]);const d=element(block,'dd',v||t.no);element(d,'small',c[k+'Source']);
      }
      element(s,'p',c.note,'note');
    }
    if(row.finders.length)element(a,'h3',t.refsTitle);
    for(const f of row.finders){
      const q=element(a,'section');element(q,'b',f.ref+' ');element(q,'span',t[f.status],'badge '+f.status);if(f.record)cite(q,f.record);element(q,'p',f.note,'sub');
    }
  }
}
$('stop').onclick=()=>{control?.abort();$('stop').disabled=true;};
$('go').onclick=async()=>{
  resetResults();control=new AbortController();
  $('stop').disabled=false;$('controls').disabled=true;$('stop').hidden=false;
  try{
    const rows=multi?JSON.parse($('batch').value):[{registration:$('registration').value,preprint:$('preprint').value,plan:input('plan'),report:input('report'),doi:$('doi').value,finders:$('refs').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)}];
    if(multi && new Blob([$('batch').value]).size>2000000)throw Error();
    if(Array.isArray(rows))destinations=rows.map(r=>typeof r?.gateway==='string'?r.gateway:'');
    results=await runBatch(rows,{pairLookup:readPublic,finderLookup:ref=>readPublic({ref}),signal:control.signal,
      progress:(i,n)=>{$('status').textContent=t.working+' '+i+' / '+n;}});
    $('status').textContent=control.signal.aborted?t.cancelled:'';
    show();$('headline').focus();
  }catch{$('status').textContent=t.invalid;}
  finally{$('controls').disabled=false;$('stop').hidden=true;}
};
