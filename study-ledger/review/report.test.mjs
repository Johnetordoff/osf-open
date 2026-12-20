import test from 'node:test';
import assert from 'node:assert/strict';
import {reportHTML,reportJSON} from './report.mjs';
import {compareRecords} from '../chatgpt/osf.mjs';
import {runBatch} from './runner.mjs';

const reg = {id:'rg123',kind:'registration',date_registered:'2026-11-27',url:'https://osf.io/rg123/',
  title:'Example plan',truncated:true,registration_responses:{P2:'Primary outcome: Sleep.'}};
const paper = {id:'pp123_v2',kind:'preprint',date_published:'2026-12-15',url:'https://osf.io/preprints/socarxiv/pp123_v2/',
  title:'Example paper',description:'Primary outcome: Mood.',prereg_links:[reg.url],preprint_doi:'https://doi.org/10.1234/example'};
const pairLookup = async () => ({reg,paper,pair:compareRecords(reg,paper)});
const finderLookup = async () => ({id:'123',source:'Zenodo',version:'2',title:'Example data',url:'https://zenodo.org/records/123',
  doi:'10.1234/example',related:[reg.url]});
const demo = {label:'Excerpts',registration:reg.id,preprint:paper.id,finders:['zenodo:123']};

test('cite exact OSF versions, dates, fields, limits and repository metadata', async ()=>{
  const rows=await runBatch([demo],{pairLookup,finderLookup});
  const html=reportHTML(rows), json=JSON.parse(reportJSON(rows));
  assert.equal(json.schema,'study-ledger/review/1');
  assert.equal(json.version,'0.3.2');
  assert.equal(json.results[0].pair.publication_minus_registration_days,18);
  assert.equal(json.results[0].comparisons.length,4);
  for (const s of [reg.url,paper.url,paper.id,reg.date_registered,paper.date_published,'18 calendar days',
    'Registration field P2','Preprint abstract','Version 2','https://zenodo.org/records/123',
    'Primary outcomes','Secondary outcomes','Statistical analysis','Shortened record','redact','misconduct',
    'https://openscholarshipframework.org/about/','@media print']) assert.ok(html.includes(s),s);
  assert.ok(html.includes('default-src \'none\''));
});

test('blocked and failed rows stay visible without fabricated chronology', async ()=>{
  const other={...paper,prereg_links:[]};
  const rows=await runBatch([demo,{}, {finders:['zenodo:123']}],{pairLookup:async()=>({
    reg,paper:other,pair:compareRecords(reg,other)}),finderLookup:async()=>{throw Error('Sensitive detail');}});
  rows[0].pair.publication_minus_registration_days=555;
  const exported=JSON.parse(reportJSON(rows));
  assert.deepEqual(exported.results.map(r=>r.status),['blocked','error','error']);
  assert.equal(exported.results[0].pair.publication_minus_registration_days,null);
  assert.equal(exported.results[2].finders[0].record,null);
  const html=reportHTML(rows);
  assert.match(html,/Review blocked/);
  assert.match(html,/Review failed/);
  assert.doesNotMatch(html,/calendar days|Sensitive detail/);
});

test('local report includes user-cited excerpts and preserves direction without exporting the manuscript',async()=>{
  const rows=await runBatch([{label:'عينة',plan:{text:'Private unrelated note. Primary outcome: صنف.',source:'Protocol p. 5'},
    report:{primary:'語彙',source:'Text p. 6'}}]);
  rows[0].debug='Internal wire data';
  rows[0].comparisons[0].report={text:'Full manuscript'};
  for(const out of [reportJSON(rows),reportHTML(rows)]) {
    assert.doesNotMatch(out,/Private unrelated|Internal wire|Full manuscript/);
    for(const word of ['عينة','صنف','語彙','Protocol p. 5','Text p. 6']) assert.ok(out.includes(word),word);
  }
  assert.match(reportHTML(rows),/<bdi dir="auto">عينة<\/bdi>/);
});

test('untrusted titles, links and notes cannot add scripts, HTML, tracking or unsafe links', async()=>{
  const rows=await runBatch([demo],{pairLookup,finderLookup});
  const r=rows[0];
  r.label='<script>alert(1)</script>';
  r.finders[0].record.title='"><img src=x onerror=alert(1)>';
  r.note='API-Key: private-sentinel';
  for(const link of ['http://osf.io/rg123/','javascript:alert(1)','https://osf.io/rg123/?view_only=private-sentinel',
    'https://doi.org/10.1234/../other','https://osf.io@bad.example/rg123','https://doi.org/10.1234/example#abc',
    'https://osf.io.evil.example/rg123/','https://evil.example']) {
    r.finders[0].record.url=link;
    const html=reportHTML(rows,'data:image/png;base64,iVBORw0KGgo" onerror="alert(1)');
    assert.doesNotMatch(html,/<script|<img|private-sentinel/);
    assert.match(html,/&lt;script&gt;/);
    const data=JSON.parse(reportJSON(rows));
    assert.equal(data.results[0].finders[0].record.url,'');
    assert.doesNotMatch(reportJSON(rows),/private-sentinel/);
  }
});

test('retain valid persistent DOI links and exact Figshare versions',async()=>{
  const rows=await runBatch([demo],{pairLookup,finderLookup});
  for (const url of ['https://doi.org/10.7910/DVN/ABCDE','https://api.figshare.com/v2/articles/123/versions/2']) {
    rows[0].finders[0].record.url=url;
    assert.ok(reportHTML(rows).includes('href="'+url+'"'));
  }
});
