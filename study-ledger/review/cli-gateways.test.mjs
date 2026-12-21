import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';

const cli=fileURLToPath(new URL('cli.mjs',import.meta.url));
const catalog=JSON.parse(readFileSync(new URL('institutions.json',import.meta.url),'utf8'));
const selected=catalog.flatMap(x=>x.repositories);
const [first,last]=[selected.find(r=>r.guide)||selected[0],selected.at(-1)];
const discovery=catalog.flatMap(x=>x.discovery)[0];
const guard='data:text/javascript,globalThis.fetch=()=>process.exit(92)';
function run(args,status=0) {
  const result=spawnSync(process.execPath,['--import',guard,cli,...args],{encoding:'utf8'});
  assert.equal(result.status,status,result.stderr);
  assert.doesNotMatch(result.stdout+result.stderr,/never-echo|invalid\.example/);
  if(status===2) return assert.equal(result.stdout,'');
  return JSON.parse(result.stdout);
}
function local(t) {
  const folder=mkdtempSync(join(tmpdir(),'study-ledger-'));
  t.after(()=>rmSync(folder,{recursive:true,force:true}));
  return payload=>{
    const path=join(folder,'cases.json');
    writeFileSync(path,JSON.stringify(payload));
    return path;
  };
}
test('local catalog supports campus aliases, collections and exact repository IDs',()=>{
  const all=run(['--institutions']);
  assert.equal(all.length,catalog.length);
  assert.deepEqual(all.flatMap(x=>x.repositories),selected);
  assert.equal(run(['--institutions','NYU'])[0].name,'New York University');
  assert.equal(run(['--institutions','纽约大学'])[0].name,'New York University');
  assert.equal(run(['--institutions',first.id])[0].id,first.id.slice(0,3));
  assert.deepEqual(run(['--institutions','missing-host.invalid']),[]);
});
test('portable choice round trips, rejects discovery and injected destinations',t=>{
  const save=local(t);
  const config=run(['--gateway',first.id]);
  assert.deepEqual(config,{format:'study-ledger/gateway-v1',gateway:first.id});
  assert.deepEqual(run([save(config),'--gateways']).cases[0].repository,first);
  for(const id of ['never-echo','https://invalid.example',discovery.id]) run(['--gateway',id],2);
  for(const input of [{...config,url:'https://invalid.example'}, {...config,format:'unknown'},
    [],Array(51).fill(config),[{label:'x'.repeat(2_000_000)}]]) run([save(input),'--gateways'],2);
});
test('each row resolves offline without printing labels, IDs, credentials, excerpts or supplied URLs',t=>{
  const cases=local(t)([
    {gateway:first.id,registration:'abc12',preprint:'def34_v1',label:'never-echo',url:'https://invalid.example'},
    {gateway:'https://invalid.example'}, {}, {gateway:last.id,plan:{text:'never-echo'},finders:['zenodo:123']},
    {gateway:discovery.id}, {gateway:{id:first.id,url:'https://invalid.example'}},null
  ]);
  const plan=run([cases,'--gateways'],1);
  assert.doesNotMatch(JSON.stringify(plan),/abc12|def34_v1|zenodo:123/);
  assert.deepEqual(plan.cases.map(x=>x.case),[1,2,3,4,5,6,7]);
  const status=r=>r.guide?'author_guide':'repository_only';
  assert.deepEqual(plan.cases.map(x=>x.status),[status(first),'invalid','unselected',status(last),'invalid','invalid','invalid']);
  assert.deepEqual(plan.cases[0].repository,first);
  assert.deepEqual(plan.cases[3].repository,last);
});
test('standard local review does not export any destination',t=>{
  const path=local(t)([{gateway:first.id,plan:{sample:30},report:{sample:30}}]);
  const data=run([path,'--json']);
  assert.equal(data.results[0].status,'reviewed');
  assert.ok(!JSON.stringify(data).includes(first.id));
});
