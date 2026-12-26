#!/usr/bin/env node
// Requires Node 22+. Files are never posted. Redirect stdout to save the report.
import {readFile,stat} from 'node:fs/promises';
import {execute,compareRecords} from '../chatgpt/osf.mjs';
import {lookupFinder} from './finder.mjs';
import {runBatch} from './runner.mjs';
import {reportHTML,reportJSON} from './report.mjs';
const [file,format='--html']=process.argv.slice(2);
if(!file || !['--html','--json'].includes(format)) {
  console.error('Usage: node review/cli.mjs cases.json [--html|--json] > report.html'); process.exit(2);
}
try {
  const statInfo=await stat(file);
  if(!statInfo.isFile() || statInfo.size>2_000_000) throw Error();
  const rows=JSON.parse(await readFile(file,'utf8'));
  const results=await runBatch(rows,{
    pairLookup:async ({registration,preprint})=>{
      const reg=await execute('osf_fetch',{kind:'registration',identifier:registration},false);
      const paper=await execute('osf_fetch',{kind:'preprint',identifier:preprint},false);
      return {reg,paper,pair:compareRecords(reg,paper)};
    },finderLookup:lookupFinder
  });
  process.stdout.write(format==='--json'?reportJSON(results):reportHTML(results));
  if (results.some(r=>r.status==='error'||r.finders.some(f=>!f.record))) process.exitCode=1;
} catch { console.error('Could not read cases. Use a JSON array of 1–50 cases in a local file up to 2 MB.'); process.exitCode=2; }
