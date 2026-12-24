// Fixtures only: no request leaves this process.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DatabaseSync} from 'node:sqlite';
import test from 'node:test';
import regional from './regional/server.mjs';
import repositories from './repositories/index.mjs';

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
function database() {
  const db = new DatabaseSync(':memory:');
  db.exec(read('schema.sql')); db.exec(read('0001_source_page.sql'));
  const DB = {prepare: sql => ({bind: (...a) => ({
    run: async () => ({meta: {changes: Number(db.prepare(sql).run(...a).changes)}}),
    first: async () => db.prepare(sql).get(...a) ?? null,
  })})};
  return {db, DB};
}
async function call(app, DB, key, name, args) {
  const response = await app.fetch(new Request(`https://example.invalid/${key}/mcp`, {method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({jsonrpc: '2.0', id: 1, method: 'tools/call', params: {name, arguments: args}})}), {DB});
  return (await response.json()).result;
}
function source(t, reply) {
  const calls = [], original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  globalThis.fetch = async url => { calls.push({url: String(url), at: Date.now()}); return reply(new URL(url)); };
  return calls;
}
const oai = url => {
  const host = url.host, op = url.searchParams.get('verb');
  const [series, id] = op === 'GetRecord' ? url.searchParams.get('identifier').split(':')[2].split('-') : [url.searchParams.get('set').split(':')[1], '7'];
  return new Response(`<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><${op}><record><header><identifier>oai:${host}:${series}-${id}</identifier><setSpec>publication:${series}</setSpec></header><metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Water &amp; research</dc:title><dc:identifier>https://${host}/${series}/1</dc:identifier></oai_dc:dc></metadata></record></${op}></OAI-PMH>`);
};
const dandi = () => Response.json({results: [{identifier: '000017', embargo_status: 'OPEN', most_recent_published_version: {version: '0.240329.1926', name: 'Distributed coding'}}]});
const busy = () => new Response('', {status: 429, headers: {'Retry-After': '7200'}});

test('many searches of one collection share a single download', async t => {
  const {db, DB} = database(), calls = source(t, oai);
  for (const query of ['water', 'research', 'nothing here', ...Array(30).fill('water')]) {
    const r = await call(repositories, DB, 'mst', 'search', {query});
    assert.equal(r.isError, false);
    assert.equal(r.structuredContent.count, query === 'nothing here' ? 0 : 1);
    assert.ok(r.structuredContent.retrievedAt);
  }
  assert.equal(calls.length, 1);
  assert.doesNotMatch(JSON.stringify(db.prepare('SELECT * FROM source_page').all()), /nothing here/);
});

test('an exact lookup still checks the source', async t => {
  const {DB} = database(), calls = source(t, oai);
  const found = await call(repositories, DB, 'mst', 'search', {query: 'water'});
  const r = await call(repositories, DB, 'mst', 'lookup', {id: found.structuredContent.records[0].id});
  assert.deepEqual(r.structuredContent.records, found.structuredContent.records);
  assert.equal(calls.length, 2);
  assert.ok(calls[1].at - calls[0].at >= 2200);
});

test('different repositories asked at once wait their turn', async t => {
  const {DB} = database(), calls = source(t, oai);
  const all = await Promise.all(['mst', 'und', 'uri'].map(key => call(repositories, DB, key, 'search', {query: 'water'})));
  assert.ok(all.every(r => !r.isError), JSON.stringify(all));
  const at = calls.map(c => c.at).sort((a, b) => a - b);
  for (let i = 1; i < at.length; i++) assert.ok(at[i] - at[i - 1] >= 2200);
});

test('regional searches asked at once wait their turn', async t => {
  const {DB} = database(), calls = source(t, dandi);
  const all = await Promise.all([1, 2, 3, 4].map(() => call(regional, DB, 'dandi', 'search', {query: 'Neuropixels'})));
  assert.deepEqual(all.map(r => r.structuredContent.outcome), Array(4).fill('success'));
  const at = calls.map(c => c.at).sort((a, b) => a - b);
  for (let i = 1; i < at.length; i++) assert.ok(at[i] - at[i - 1] >= 800);
});

test('a requested pause is kept, explained and uses no budget', async t => {
  const {db, DB} = database(), calls = source(t, busy);
  for (let i = 0; i < 3; i++) {
    const {structuredContent: r, isError} = await call(regional, DB, 'dandi', 'search', {query: 'Neuropixels'});
    assert.equal(isError, true); assert.equal(r.outcome, 'throttled'); assert.equal(r.reason, 'provider_hold');
    assert.ok(r.retryAfterSeconds > 7100 && r.retryAfterSeconds <= 7200);
  }
  assert.equal(calls.length, 1);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM direct_rate').get().n, 1);
});

test('a full hour is refused at once with the time a slot frees', async t => {
  const {db, DB} = database(), calls = source(t, dandi), start = Date.now();
  for (let i = 0; i < 40; i++) db.prepare('INSERT INTO direct_rate VALUES(?,?)').run('api.dandiarchive.org', start - 1800000 - i);
  const {structuredContent: r} = await call(regional, DB, 'dandi', 'search', {query: 'Neuropixels'});
  assert.equal(r.reason, 'hourly_limit');
  assert.ok(Math.abs(r.retryAfterSeconds - 1800) < 5, String(r.retryAfterSeconds));
  assert.equal(calls.length, 0); assert.ok(Date.now() - start < 1000);
});

test('a dated saved page answers searches while a source is paused', async t => {
  const {db, DB} = database(); let reply = oai; source(t, url => reply(url));
  await call(repositories, DB, 'mst', 'search', {query: 'water'});
  const old = Date.now() - 24 * 3600000;
  db.prepare('UPDATE source_page SET fetched_ms=?').run(old); db.exec('DELETE FROM direct_rate'); reply = busy;
  const r = await call(repositories, DB, 'mst', 'search', {query: 'water'});
  assert.equal(r.structuredContent.count, 1);
  assert.equal(r.structuredContent.retrievedAt, new Date(old).toISOString());
  db.prepare('UPDATE source_page SET fetched_ms=?').run(Date.now() - 8 * 24 * 3600000);
  assert.equal((await call(repositories, DB, 'mst', 'search', {query: 'water'})).structuredContent.status, 'throttled');
});

test('whole regional catalogs are reused but searches are not saved', async t => {
  const {db, DB} = database();
  const calls = source(t, url => url.host === 'opendataphilly.org' ? Response.json([{url: '/datasets/parks/', title: 'City parks'}]) : dandi());
  for (let i = 0; i < 3; i++) assert.equal((await call(regional, DB, 'open-data-philly', 'search', {query: 'parks'})).structuredContent.outcome, 'success');
  assert.equal(calls.length, 1);
  await call(regional, DB, 'dandi', 'search', {query: 'Neuropixels'});
  assert.deepEqual(db.prepare('SELECT key FROM source_page').all().map(r => r.key), ['https://opendataphilly.org/datasets.json']);
});
