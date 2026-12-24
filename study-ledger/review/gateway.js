// Shared by Review, the independent local page and the signed-in workspace.
// Only the built-in directory can supply a link. Study data stays in this instance.
function mountGateway(host, {institutions, labels:t, title='', initial='', onSave, saved=[], prior}) {
  const el=(p,tag,text='',cls='')=>{
    const n=document.createElement(tag);
    n.textContent=text;
    if(cls)n.className=cls;
    p.append(n);
    return n;
  };
  const button=(p,text,fn,cls='')=>{
    const b=el(p,'button',text,cls); b.type='button'; b.onclick=fn; return b;
  };
  const link=(p,text,href)=>{
    const u=new URL(href);
    if(u.protocol!=='https:' || u.username || u.password)throw Error('Invalid directory URL');
    const a=el(p,'a',text); a.href=u.href; a.target='_blank'; a.rel='noopener noreferrer';
    a.referrerPolicy='no-referrer'; return a;
  };
  const input=(p,name,tag='input')=>{
    const l=el(p,'label'); el(l,'span',name);
    const f=el(l,tag); f.dir='auto'; f.autocomplete='off'; f.spellcheck=false;
    return f;
  };
  function download(data,filename){
    const a=el(host,'a');
    a.download=filename;
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}));
    a.href=url; a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  const fold=v=>v.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const search=institutions.map(c=>[c,fold([c.name,c.location,c.id,...c.aliases,
    ...c.repositories.flatMap(r=>[r.name,new URL(r.url).hostname])].join(' '))]);
  const lookup=new Map(institutions.flatMap(c=>c.repositories.map(r=>[r.id,[c,r]])));
  host.replaceChildren();
  host.classList.add('gateway');
  const find=input(host,t.filter); find.type='search'; find.maxLength=120;
  const grid=el(host,'div','','gw-grid');
  const campus=input(grid,t.institution,'select'), repo=input(grid,t.repository,'select');
  const live=el(host,'div','','gw-status'); live.setAttribute('role','status');
  const info=el(host,'div','','gw-info'); info.hidden=true;
  const commands=el(host,'details'); el(commands,'summary',t.import);
  const load=el(commands,'input'); load.setAttribute('aria-label',t.import); load.type='file'; load.accept='.json,application/json';
  const draft=el(host,'details','','gw-draft'); draft.hidden=true;
  el(draft,'summary',t.prepare); el(draft,'p',t.local,'gw-muted');
  const fields=el(draft,'div','','gw-grid');
  const values={};
  for(const k of ['title','creators','kind','license','access','note','files']){
    const tag=k==='kind'?'select':['note','files'].includes(k)?'textarea':'input';
    const f=values[k]=input(fields,t[k],tag);
    if(tag==='select')for(const opt of ['','article','dataset','software','thesis','other'])
      f.add(new Option(opt?t[opt]:'—',opt));
    else f.maxLength=tag==='textarea'?4000:400;
    f.required=!['note','files'].includes(k);
  }
  const checkLabel=el(draft,'label','','gw-confirm');
  const consent=el(checkLabel,'input'); consent.type='checkbox'; consent.autocomplete='off';
  el(checkLabel,'span',t.checks);
  const actions=el(draft,'div','','gw-actions');
  const preview=el(draft,'div','','gw-preview'); preview.hidden=true;
  let active, selected, generation=0;
  function invalidate() {
    preview.replaceChildren(); preview.hidden=true; consent.checked=false;
  }
  function clearDraft(){
    for(const [k,f] of Object.entries(values))f.value=k==='title'?title.slice(0,400):'';
    invalidate(); draft.open=false;
  }
  function selectRepository(id) {
    ++generation;
    const prior=selected;
    selected=lookup.get(id)?.[1];
    if(selected && !active?.repositories.includes(selected))selected=undefined;
    repo.value=selected?.id||'';
    invalidate(); info.replaceChildren(); info.hidden=!active;
    draft.hidden=!selected;
    live.textContent=prior && selected && prior!==selected?t.changed:'';
    if(!active)return;
    const c=el(info,'div','','gw-campus');
    el(c,'strong',active.name).dir='auto';
    el(c,'span',active.location,'gw-muted').dir='auto';
    link(c,t.profile,active.profile);
    if(!selected){
      if(!active.repositories.length)el(info,'p',t.missing);
      return;
    }
    el(info,'h3',selected.name).dir='auto';
    el(info,'div',selected.url,'gw-address').dir='ltr';
    if(selected.route)el(info,'p',t['route'+selected.route[0].toUpperCase()+selected.route.slice(1)]);
    if(selected.scope==='collection')el(info,'p',t.limited,'gw-muted');
    if(t.heading==='Publishing gateway' && selected.note)el(info,'p',selected.note,'gw-muted');
    if(selected.fees)el(info,'p',t.fee);
    if(!selected.guide)el(info,'p',t.landing,'gw-muted');
    const row=el(info,'div','','gw-actions');
    if(selected.guide)link(row,t.guide,selected.guide);
    if(selected.url!==selected.guide)link(row,t.open,selected.url);
    if(onSave && !saved.includes(selected.id)){
      button(row,t.link,()=>onSave(selected.id),'gw-primary');
      el(info,'p',t.unsaved,'gw-muted');
    }
    if(onSave && saved.includes(selected.id))el(row,'span',t.savedChoice,'gw-muted');
    button(row,t.export,()=>download({format:'study-ledger/gateway-v1',gateway:selected.id},'study-ledger-destination.json'));
  }
  function selectCampus(c,id='') {
    active=c; campus.value=c?.id||'';
    repo.replaceChildren(new Option(t.choose,''));
    for(const item of c?.repositories||[])repo.add(new Option(item.name,item.id));
    repo.disabled=!c?.repositories.length;
    selectRepository(id);
  }
  function filter(){
    const terms=fold(find.value).split(' ');
    const exact=fold(find.value);
    const rank=c=>[c.id,c.name,...c.aliases].some(v=>fold(v)===exact)?0:1;
    const rows=search.filter(([,s])=>terms.every(term=>s.includes(term))).map(([c])=>c);
    if(exact)rows.sort((a,b)=>rank(a)-rank(b));
    campus.replaceChildren(new Option(t.choose,''));
    for(const c of rows)campus.add(new Option(c.name,c.id));
    campus.disabled=!rows.length;
    selectCampus(rows.length===1 || (rows.length>1 && exact && !rank(rows[0]) && rank(rows[1]))?rows[0]:undefined);
    if(!rows.length)live.textContent=t.none;
  }
  function choose(id){
    find.value=''; filter();
    const match=lookup.get(id);
    if(match){selectCampus(match[0],id);live.textContent=t.savedChoice;return true;}
    const institution=institutions.find(c=>c.id===id);
    if(institution){selectCampus(institution);return true;}
    if(id)live.textContent=t.unknown;
    return false;
  }
  find.oninput=filter;
  campus.onchange=()=>selectCampus(institutions.find(c=>c.id===campus.value));
  repo.onchange=()=>selectRepository(repo.value);
  load.onchange=async()=>{
    const file=load.files[0]; if(!file)return;
    const attempt=++generation;
    try {
      if(file.size>512)throw Error();
      const spec=JSON.parse(await file.text());
      if(attempt!==generation)return;
      if(!spec || spec.format!=='study-ledger/gateway-v1' || Object.keys(spec).length!==2 ||
        !lookup.has(spec.gateway))throw Error();
      choose(spec.gateway);
    } catch {
      if(attempt===generation){choose('');live.textContent=t.fileError;}
    } finally {if(load.files[0]===file)load.value='';}
  };
  fields.oninput=invalidate; fields.onchange=invalidate;
  consent.onchange=()=>{preview.hidden=true;preview.replaceChildren();};
  button(actions,t.preview,()=>{
    preview.hidden=false; preview.replaceChildren();
    const invalid=Object.values(values).find(f=>f.required && !f.value.trim());
    if(!selected || invalid || !consent.checked){
      el(preview,'p',t.required).setAttribute('role','alert');
      (invalid||consent).focus();return;
    }
    const metadata=Object.fromEntries(Object.entries(values).map(([k,f])=>[k,f.value.trim()]));
    const data={format:'study-ledger/submission-draft-v1',status:'local_draft',
      institution:{id:active.id,name:active.name},destination:{...selected},metadata};
    const head=el(preview,'h3',t.draft); head.tabIndex=-1;
    el(preview,'p',active.name+' · '+selected.name).dir='auto';
    el(preview,'p',selected.url,'gw-address').dir='ltr';
    const dl=el(preview,'dl');
    for(const [k,v] of Object.entries(metadata)){
      if(!v)continue;
      el(dl,'dt',t[k]); el(dl,'dd',k==='kind'?t[v]:v).dir='auto';
    }
    const links=el(preview,'div','','gw-actions');
    button(links,t.save,()=>download(data,'study-ledger-draft.json'),'gw-primary');
    link(links,selected.guide?t.guide:t.open,selected.guide||selected.url);
    head.focus();
  },'gw-primary');
  button(actions,t.reset,clearDraft);
  clearDraft(); choose(initial);
  if(prior){
    for(const [k,f] of Object.entries(values))f.value=prior.values[k];
    draft.open=prior.open;
  }
  return {choose, snapshot:()=>({id:selected?.id||active?.id||'',open:draft.open,
    values:Object.fromEntries(Object.entries(values).map(([k,f])=>[k,f.value]))}), focus:()=>{find.focus();host.scrollIntoView({block:'nearest'});}};
}
