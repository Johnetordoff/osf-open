// Each row is independent. Only public, syntactically valid IDs can cross the network.
import {compareEvidence} from './engine.mjs';
import {assessFinder} from './finder.mjs';

const string = (s, max = 320) => {
  if (s == null) return '';
  if (typeof s !== 'string' || s.length > max) throw new Error('Unexpected field type or length.');
  return s.trim();
};
function side(s = {}) {
  if (!s || Array.isArray(s) || typeof s !== 'object') throw new Error('Expected an evidence object.');
  const o = {source:string(s.source),text:string(s.text,75000)};
  for (const k of ['primary','secondary','sample','analysis'])
    o[k]=string(k==='sample' && Number.isSafeInteger(s[k]) ? String(s[k]) : s[k],4000);
  return o;
}
export function normalizeCase(row) {
  const registration=string(row.registration).toLowerCase(), preprint=string(row.preprint).toLowerCase();
  if ((registration || preprint) && (!/^[a-z0-9]{5,12}$/.test(registration) ||
      !/^[a-z0-9]{5,12}_v[1-9][0-9]{0,5}$/.test(preprint))) throw new Error('Supply both public IDs, including a preprint version, or leave both blank.');
  const finders = row.finders ?? [];
  if (!Array.isArray(finders) || finders.length>5) throw new Error('Use up to five repository references per row.');
  const refs = [...new Set(finders.map(f=>string(f)))];
  if (refs.some(s=>!s || !/^(?:(?:zenodo|figshare):[1-9][0-9]{0,14}(?:\.v[1-9]\d{0,5})?|(?:(?:dataverse|crossref|datacite|doi):|https:\/\/doi\.org\/)?10\.\d{4,9}\/[a-z0-9._;()+\/-]{1,210})$/i.test(s))) throw new Error('Use public Finder IDs or DOI references only.');
  if (row.doi && !/^(?:https:\/\/doi\.org\/)?10\.\d{4,9}\/[a-z0-9._;()+\/-]{1,210}$/i.test(string(row.doi))) throw new Error('Check the reference DOI.');
  const plan=side(row.plan), report=side(row.report);
  if (!registration && !refs.length && ![plan,report].some(s=>[s.text,s.sample,s.analysis,s.primary,s.secondary].some(Boolean)))
    throw new Error('Enter two excerpts, an OSF pair or a Finder reference.');
  return {label:string(row.label,150),registration,preprint,plan,report,finders:refs,doi:string(row.doi)};
}

function evidence(side,record,kind) {
  const entries = kind==='plan' ?
    [['Registration description',record?.description],...Object.entries(record?.registration_responses||{}).map(([k,v])=>['Registration field '+k,v])] :
    [['Preprint abstract',record?.description]];
  const selected = entries.filter(([,v])=>typeof v==='string' && v.trim());
  const user = side.source || (kind==='plan' ? 'Supplied plan' : 'Supplied report');
  return {
    side:{...side,text:side.text||selected.map(([,v])=>v).join('\n')},
    cite(key,value) {
      if (side[key] || side.text) return user+' (supplied)';
      if (!record) return 'No source supplied';
      const norm=s=>s.replace(/\s+/g,' ').trim().toLowerCase();
      const hits=selected.filter(([,v])=>value && norm(v).includes(norm(value))).map(([k])=>k);
      return (hits.join(', ') || (kind==='plan'?'Registration excerpt':'Preprint abstract'))+' · '+record.id;
    }
  };
}
export function compareWithSources(plan,report,reg,paper) {
  const left=evidence(plan,reg,'plan'), right=evidence(report,paper,'report');
  return compareEvidence(left.side,right.side).map(r=>({...r,
    planSource:left.cite(r.key,r.planned),reportSource:right.cite(r.key,r.reported)}));
}
export async function runBatch(rows,{pairLookup,finderLookup,progress=()=>{},signal}={}) {
  if (!Array.isArray(rows)||rows.length<1||rows.length>50) throw new Error('Enter 1 to 50 cases in a JSON array.');
  const results=[], pairs=new Map(), refs=new Map();
  let stop=false;
  async function read(cache,id,fn) {
    if (!cache.has(id)) {
      if (stop || signal?.aborted) throw new Error('paused');
      const promise=Promise.resolve().then(fn).catch(e=>{
        if (e?.status===429 || e?.retryAfter!=null) stop=true;
        throw e;
      });
      cache.set(id,promise);
    }
    return cache.get(id);
  }
  for (const [i,input] of rows.entries()) {
    if (signal?.aborted) break;
    progress(i+1,rows.length);
    const out={label:'Case '+(i+1),status:'error',note:'',pair:null,comparisons:[],finders:[]};
    results.push(out);
    let row;
    try { row=normalizeCase(input||{}); }
    catch(e) { out.note=e.message; continue; }
    out.label=row.label||out.label;
    const {registration,preprint,plan,report}=row;
    let reg,paper;
    try {
      if (registration) {
        const data=await read(pairs,registration+':'+preprint,()=>pairLookup({registration,preprint}));
        if (data?.pair?.registration?.id!==registration || data?.pair?.preprint?.id!==preprint ||
            data.reg?.id!==registration || data.paper?.id!==preprint) throw new Error();
        reg=data.reg; paper=data.paper; out.pair=data.pair;
        if (out.pair.link_status!=='explicit' || reg.withdrawn || paper.withdrawn) {
          out.status='blocked';
          out.note='No usable explicit link between these records. Study comparisons withheld.';
          continue;
        }
      }
      const hasLocal=[plan,report].some(s=>s.text||s.sample||s.primary||s.secondary||s.analysis);
      out.comparisons=registration || hasLocal ? compareWithSources(plan,report,reg,paper) : [];
      out.status='reviewed';
      out.note=registration ? 'Explicit OSF link. Public excerpts may be incomplete.' :
        hasLocal ? 'Supplied sources only. Study identity has not been independently established.' : 'Repository metadata only.';
      if (registration && hasLocal) out.note+=' Supplied evidence overrides public excerpts. Confirm its source and version.';
      const expected=row.doi||paper?.preprint_doi||paper?.doi||'';
      for(const ref of row.finders) {
        try {
          const record=await read(refs,ref,()=>finderLookup(ref));
          const assessment=assessFinder(record,{doi:expected,registration,preprint,title:paper?.title});
          out.finders.push({ref,record,...assessment,note:assessment.note+(expected?' Reference DOI: '+expected:'')});
        } catch {
          out.finders.push({ref,record:null,status:'missing',note:stop?'Lookup paused due to a rate limit.':'Record or exact version unavailable. Check the ID and provider.'});
        }
      }
      if (out.finders.some(f=>f.status==='missing')) {
        out.note+=' One or more repository checks were incomplete.';
        if (!out.comparisons.length && out.finders.every(f=>!f.record)) out.status='error';
      }
    } catch {
      out.note=stop?'Public lookup limit reached. Retry outstanding rows later.':'Could not verify both public OSF records and versions. Check the IDs or provider.';
    }
  }
  return results;
}
