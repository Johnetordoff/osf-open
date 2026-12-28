import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeHandler} from './collector.mjs';
import bundled from './bundle.mjs';

const base = 'https://example.test';
const plugin = 'finder-for-zenodo';
const vote = (extra={}) => ({plugin, client:'codex', digest:'a'.repeat(64), day:new Date().toISOString().slice(0,10),
  found:'yes', accurate:'', improve:'', proof:'synthetic-proof', qa:false, bot:false, ...extra});
const verdict = (extra={}) => ({success:true, hostname:'osf-open-research.johnetordoff.chatgpt.site',
  action:'plugin_feedback', cdata:plugin, ...extra});
function fixture(extra={}) {
  const writes = [];
  const env = {INGEST_TOKEN:'write', QA_TOKEN:'qa', QUALITY_TEST_TOKEN:'quality', FEEDBACK_TURNSTILE:'synthetic-secret',
    DB:{prepare:sql=>({bind:(...params)=>({sql, params, run:async()=>{writes.push({sql,params});}})})}, ...extra};
  return {env, writes};
}
const post = (handler, env, value, token='write') => handler.fetch(new Request(base+'/plugin-feedback', {method:'POST',
  headers:{authorization:'Bearer '+token}, body:JSON.stringify(value)}), env);

for (const [label, handler] of [['source', makeHandler()], ['deployed bundle', bundled]]) {
  test(label+': a verified answer is stored with fixed fields only', async t => {
    const check = t.mock.method(globalThis, 'fetch', async()=>Response.json(verdict()));
    const {env, writes} = fixture();
    assert.equal((await post(handler, env, vote())).status, 202);
    assert.equal(check.mock.callCount(), 1);
    assert.equal(writes.length, 1);
    assert.match(writes[0].sql, /INSERT INTO plugin_feedback_v2/);
    assert.deepEqual(writes[0].params, [vote().day, plugin, 'a'.repeat(64), 'codex', 'yes', '', '']);
  });
}
const handler = makeHandler();
test('unauthorized, QA and unconfigured requests never reach verification', async t => {
  const check = t.mock.method(globalThis, 'fetch', async()=>Response.json(verdict()));
  const {env, writes} = fixture();
  for (const token of ['wrong','qa','quality']) assert.equal((await post(handler, env, vote(), token)).status, 401);
  assert.equal((await post(handler, fixture({FEEDBACK_TURNSTILE:undefined}).env, vote())).status, 503);
  assert.equal(check.mock.callCount(), 0);
  assert.equal(writes.length, 0);
});
test('unknown plugins, extra fields, stale days and empty answers are rejected', async t => {
  const check = t.mock.method(globalThis, 'fetch', async()=>Response.json(verdict()));
  const {env, writes} = fixture();
  for (const extra of [{plugin:'not-a-product'},{plugin:'publisher-188'},{comment:'free text'},{day:'2020-01-01'},{found:''},
    {found:'maybe'},{qa:true},{bot:true},{digest:'short'},{proof:''}])
    assert.equal((await post(handler, env, vote(extra))).status, 400, JSON.stringify(extra));
  assert.equal(check.mock.callCount(), 0);
  assert.equal(writes.length, 0);
});
test('products outside this repository need the FEEDBACK_PLUGINS variable', async t => {
  t.mock.method(globalThis, 'fetch', async()=>Response.json(verdict({cdata:'synthetic-product'})));
  const value = vote({plugin:'synthetic-product'});
  assert.equal((await post(handler, fixture().env, value)).status, 400);
  assert.equal((await post(handler, fixture({FEEDBACK_PLUGINS:'other-product, synthetic-product'}).env, value)).status, 202);
});
test('failed, mismatched and test verifications store nothing', async t => {
  const results = [{success:false},{hostname:'example.test'},{action:'other'},{cdata:'study-ledger'},{metadata:{ephemeral_id:'test'}}];
  t.mock.method(globalThis, 'fetch', async()=>Response.json(verdict(results.shift())));
  const {env, writes} = fixture();
  while (results.length) assert.equal((await post(handler, env, vote())).status, 403);
  assert.equal(writes.length, 0);
});
test('a missing feedback table cannot stop the rest of the daily cleanup', async () => {
  const batches = [], jobs = [];
  const statement = sql => ({sql, bind:()=>statement(sql), first:async()=>null,
    run:async()=>{ if (sql.includes('plugin_feedback_v2')) throw Error('missing table'); }});
  // The provider hold keeps the hourly checks from making any lookup.
  const env = {DB:{prepare:statement, batch:async list=>batches.push(list)}};
  await makeHandler(async()=>new Response(null,{status:503})).scheduled(
    {cron:'17 * * * *', scheduledTime:Date.UTC(2026,11,28,3,17)}, env, {waitUntil:job=>jobs.push(job)});
  await Promise.all(jobs);
  assert.ok(batches.some(list => list.some(item => item.sql.includes('DELETE FROM feedback_vote'))));
});
