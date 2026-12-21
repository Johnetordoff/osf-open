#!/usr/bin/env node
// Requires Node 22+. Files are never posted. Redirect stdout to save the report.
import {readFile,stat} from 'node:fs/promises';
import {execute,compareRecords} from '../chatgpt/osf.mjs';
import {lookupFinder} from './finder.mjs';
import {runBatch} from './runner.mjs';
import {reportHTML,reportJSON} from './report.mjs';
const [file,option,...extra]=process.argv.slice(2);
const directory=file==='--institutions' || file==='--gateway';
const format=option ?? '--html';
if(!file || extra.length || (!directory && !['--html','--json','--gateways'].includes(format))) {
  console.error('Usage: node review/cli.mjs cases.json [--html|--json|--gateways]\n' +
    '       node review/cli.mjs --institutions [search]\n       node review/cli.mjs --gateway ID');
  process.exit(2);
}
async function readCases() {
  const statInfo=await stat(file);
  if(!statInfo.isFile() || statInfo.size>2_000_000) throw Error();
  return JSON.parse(await readFile(file,'utf8'));
}
async function review(rows) {
  const results=await runBatch(rows,{
    pairLookup:async ({registration,preprint})=>{
      const reg=await execute('osf_fetch',{kind:'registration',identifier:registration},false);
      const paper=await execute('osf_fetch',{kind:'preprint',identifier:preprint},false);
      return {reg,paper,pair:compareRecords(reg,paper)};
    },finderLookup:lookupFinder
  });
  process.stdout.write(format==='--json'?reportJSON(results):reportHTML(results));
  if (results.some(r=>r.status==='error'||r.finders.some(f=>!f.record))) process.exitCode=1;
}

// Local destination choices never enter the review, public lookups or reports.
async function gateways() {
  const version='study-ledger/gateway-v1';
  const catalog=JSON.parse(await readFile(new URL('./institutions.json',import.meta.url),'utf8'));
  const targets=new Map();
  const entries=catalog.map(({id,name,location,profile,repositories,aliases=[]})=>{
    const choices=repositories.filter(r=>['repository','collection'].includes(r.scope));
    for(const repo of choices) {
      if(!repo.id.startsWith(id+'-') || targets.has(repo.id)) throw Error();
      targets.set(repo.id,{institution:name,repository:repo});
    }
    return {id,name,location,profile,aliases,repositories:choices};
  });
  if(file==='--institutions') {
    const query=(option??'').trim().normalize().toLowerCase();
    const matches=s=>s.normalize().toLowerCase().includes(query);
    const campus=x=>x.id===query || [x.name,x.location,...x.aliases].some(matches);
    const repository=x=>x.repositories.some(r=>r.id===query || [r.name,r.platform,r.url].some(matches));
    // A campus name takes precedence over a shared hosting domain.
    return [...entries.filter(campus),...entries.filter(x=>!campus(x) && repository(x))];
  }
  if(file==='--gateway') {
    if(!targets.has(option)) throw Error();
    return {format:version,gateway:option};
  }
  const input=await readCases();
  const standalone=input?.format===version && Object.keys(input).length===2 && Object.hasOwn(input,'gateway');
  const rows=standalone ? [input] : input;
  if(!Array.isArray(rows) || !rows.length || rows.length>50) throw Error();
  const cases=rows.map((row,index)=>{
    const n=index+1;
    if(row && typeof row==='object' && !Array.isArray(row)) {
      if(!Object.hasOwn(row,'gateway')) return {case:n,status:'unselected'};
      const target=targets.get(row.gateway);
      if(target) return {case:n,status:target.repository.guide?'author_guide':'repository_only',...target};
    }
    process.exitCode=1;
    return {case:n,status:'invalid'};
  });
  return {instruction:'Check eligibility, collection, rights, fees and embargo with the institution. '+
    'Sign in and submit there separately. No files or metadata were sent.',cases};
}

if(directory || format==='--gateways') {
  try { process.stdout.write(JSON.stringify(await gateways(),null,2)+'\n'); }
  catch {
    console.error('Check the local directory, case file and destination ID. Run --institutions to list available choices.');
    process.exitCode=2;
  }
} else {
  try { await review(await readCases()); }
  catch { console.error('Could not read cases. Use a JSON array of 1–50 cases in a local file up to 2 MB.'); process.exitCode=2; }
}
