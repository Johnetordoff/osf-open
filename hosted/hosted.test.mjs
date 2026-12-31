// Fixtures only: no request leaves this process.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DatabaseSync} from 'node:sqlite';
import test from 'node:test';
import regional from './regional/server.mjs';
import repositories from './repositories/index.mjs';
import {finders as r1} from './repositories/r1.mjs';

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
test('MCP display titles match the public directory and leave package IDs intact', async () => {
  const titles = JSON.parse(read('../plugin-index/titles.json'));
  for (const app of [repositories, regional]) {
    const root = 'https://example.invalid';
    const page = await (await app.fetch(new Request(root + '/'), {})).text();
    const links = [...page.matchAll(/<code>https:\/\/example\.invalid(\/[a-z0-9-]+\/mcp)<\/code>/g)];
    assert.ok(links.length > 0);
    for (const [, route] of links) {
      const response = await app.fetch(new Request(root + route, {method: 'POST',
        headers: {'content-type': 'application/json'},
        body: JSON.stringify({jsonrpc: '2.0', id: 1, method: 'initialize'})}), {});
      const info = (await response.json()).result.serverInfo;
      assert.match(info.name, /^finder-for-[a-z0-9-]+$/);
      assert.match(info.title, /^(?:Finder for .+|.+ Finder)$/);
      assert.ok(page.includes('>' + info.title + '<'), route);
      if (Object.hasOwn(titles, info.name)) assert.equal(info.title, titles[info.name]);
    }
  }
});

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
// Pauses take no real time: each turn of the event loop moves the clock on by a millisecond.
function fastClock(t) {
  let on = true;
  t.mock.timers.enable({apis: ['Date', 'setTimeout'], now: Date.now()});
  t.after(() => { on = false; });
  setImmediate(function step() { if (on) { t.mock.timers.tick(1); setImmediate(step); } });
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
// The limiter spaces the slots exactly. Each request leaves a moment after its slot, so two sends may sit slightly closer.
function spaced(db, calls, gap, count) {
  const steps = list => list.sort((a, b) => a - b).slice(1).map((at, i) => at - list[i]);
  const slots = steps(db.prepare('SELECT ts FROM direct_rate').all().map(row => row.ts)), sent = steps(calls.map(c => c.at));
  assert.equal(slots.length, count - 1); assert.equal(sent.length, count - 1);
  assert.ok(slots.every(ms => ms >= gap), `slots ${slots} ms apart, not ${gap}`);
  assert.ok(sent.every(ms => ms >= gap - 100), `requests ${sent} ms apart, not about ${gap}`);
}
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
  fastClock(t);
  const {db, DB} = database(), calls = source(t, oai);
  const found = await call(repositories, DB, 'mst', 'search', {query: 'water'});
  const r = await call(repositories, DB, 'mst', 'lookup', {id: found.structuredContent.records[0].id});
  assert.deepEqual(r.structuredContent.records, found.structuredContent.records);
  spaced(db, calls, 2200, 2);
});

test('different repositories asked at once wait their turn', async t => {
  fastClock(t);
  const {db, DB} = database(), calls = source(t, oai);
  const all = await Promise.all(['mst', 'und', 'uri'].map(key => call(repositories, DB, key, 'search', {query: 'water'})));
  assert.ok(all.every(r => !r.isError), JSON.stringify(all));
  spaced(db, calls, 2200, 3);
});

test('regional searches asked at once wait their turn', async t => {
  fastClock(t);
  const {db, DB} = database(), calls = source(t, dandi);
  const all = await Promise.all([1, 2, 3, 4].map(() => call(regional, DB, 'dandi', 'search', {query: 'Neuropixels'})));
  assert.deepEqual(all.map(r => r.structuredContent.outcome), Array(4).fill('success'));
  spaced(db, calls, 800, 4);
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

const r1Row = cfg => cfg.alex
  ? {id: 'https://openalex.org/W10', display_name: 'River <i>study</i>', authorships: [{author: {display_name: 'A Lee'}}], publication_date: '2020-01-02',
    locations: [{source: {id: 'https://openalex.org/' + cfg.alex, type: 'repository'}, landing_page_url: 'http://hdl.handle.net/2047/123'}]}
  : {id: '10.1234/abc', relationships: {client: {data: {id: cfg.client}}},
    attributes: {state: 'findable', titles: [{title: 'River study'}], creators: [{name: 'A Lee'}], publicationYear: 2020, url: new URL('/x', cfg.home).href}};
const r1Reply = (cfg, row) => url => {
  assert.equal(url.host, cfg.alex ? 'api.openalex.org' : 'api.datacite.org');
  if (url.pathname.split('/').length > 2) return Response.json(cfg.alex ? row : {data: row});
  if (cfg.alex) assert.equal(url.searchParams.get('filter'), 'locations.source.id:' + cfg.alex);
  else assert.equal(url.searchParams.get('client-id'), cfg.client);
  return Response.json(cfg.alex ? {results: [row]} : {data: [row]});
};

test('the 13 R1 routes match the packaged sources', () => {
  const rows = read('../university/r1_profiles.tsv').trim().split('\n').slice(1).map(l => l.split('\t'));
  assert.deepEqual(Object.values(r1).map(({cfg}) => [cfg.alex ?? cfg.client, cfg.slug, cfg.title, cfg.school].join()).sort(),
    rows.map(([id, slug, name, school]) => [id, 'finder-for-' + slug, name, school].join()).sort());
});

test('each R1 route searches, then confirms the same record', async t => {
  let current; const calls = source(t, url => current(url));
  for (const [key, {cfg}] of Object.entries(r1)) {
    const {DB} = database(); current = r1Reply(cfg, r1Row(cfg)); calls.length = 0;
    const found = await call(repositories, DB, key, 'search', {query: 'river study'});
    assert.equal(found.isError, false, key); assert.equal(found.structuredContent.records[0].title, 'River study');
    // The wait between requests is tested below. Clear it here to keep this quick.
    await DB.prepare('DELETE FROM direct_rate WHERE ts>?').bind(0).run();
    const one = await call(repositories, DB, key, 'lookup', {id: found.structuredContent.records[0].id});
    assert.deepEqual(one.structuredContent.records, found.structuredContent.records); assert.equal(calls.length, 2);
  }
});

test('R1 routes refuse records from elsewhere, bad input and extra arguments', async t => {
  const {DB} = database(); let current; const calls = source(t, url => current(url));
  const uva = r1Row(r1.uva.cfg), cmu = r1Row(r1.cmu.cfg);
  for (const [key, row] of [['uva', {...uva, attributes: {...uva.attributes, url: 'https://libraetd.lib.virginia.edu/x'}}],
    ['uva', {...uva, relationships: {client: {data: {id: 'kmot.rdr'}}}}], ['uva', {...uva, attributes: {...uva.attributes, state: 'registered'}}],
    ['cmu', {...cmu, locations: [{...cmu.locations[0], source: {id: 'https://openalex.org/S1', type: 'repository'}}]}], ['cmu', {...cmu, id: 'https://openalex.org/W11'}]]) {
    current = r1Reply(r1[key].cfg, row); await DB.prepare('DELETE FROM direct_rate WHERE ts>?').bind(0).run();
    assert.equal((await call(repositories, DB, key, 'lookup', {id: key === 'uva' ? uva.id : 'W10'})).structuredContent.status, 'filtered');
  }
  const before = calls.length;
  for (const [key, name, args] of [['uva', 'search', {query: 'client:* OR x'}], ['uva', 'lookup', {id: '10.1234/../x'}], ['cmu', 'lookup', {id: '10.1234/abc'}],
    ['cmu', 'search', {query: 'my password'}], ['cmu', 'search', {query: 'river', source: 'S1'}], ['cmu', 'search', {}]])
    assert.equal((await call(repositories, DB, key, name, args)).structuredContent.status, 'input');
  assert.equal(calls.length, before);
});

test('R1 searches asked at once wait, and a pause names its end', async t => {
  fastClock(t);
  const {db, DB} = database(); let current = r1Reply(r1.cmu.cfg, r1Row(r1.cmu.cfg)); const calls = source(t, url => current(url));
  const all = await Promise.all([1, 2, 3].map(() => call(repositories, DB, 'cmu', 'search', {query: 'river'})));
  assert.ok(all.every(r => !r.isError));
  spaced(db, calls, 1100, 3);
  await DB.prepare('DELETE FROM direct_rate WHERE ts>?').bind(0).run(); current = busy;
  const r = (await call(repositories, DB, 'cmu', 'search', {query: 'river'})).structuredContent;
  assert.equal(r.reason, 'provider_hold'); assert.ok(r.retryAfterSeconds > 7100);
});

test('all 13 R1 routes withhold conflicting citation copies in either order', async t => {
  let rows; source(t, url => Response.json(url.host === 'api.openalex.org' ? {results: rows} : {data: rows}));
  for (const [key, {cfg}] of Object.entries(r1)) {
    const first = r1Row(cfg), other = structuredClone(first);
    other.id = cfg.alex ? 'https://openalex.org/W20' : '10.1234/neighbor';
    const mutations = cfg.alex ? [
      r => {r.display_name = 'Wrong title';}, r => {r.authorships[0].author.display_name = 'Wrong author';},
      r => {r.publication_date = '2021-01-02';}, r => {r.locations = [];}
    ] : [
      r => {r.attributes.titles[0].title = 'Wrong title';}, r => {r.attributes.creators[0].name = 'Wrong author';},
      r => {r.attributes.publicationYear = 2021;}, r => {r.attributes.state = 'registered';},
      r => {r.attributes.doi = '10.1234/wrong';}, r => {r.attributes.url = 'ftp://' + new URL(cfg.home).hostname + '/x';}
    ];
    for (const mutate of mutations) {
      const second = structuredClone(first); mutate(second);
      for (const pair of [[first, second], [second, first]]) {
        rows = [...pair, other];
        const {DB} = database();
        const got = await call(repositories, DB, key, 'search', {query: 'river study'});
        assert.equal(got.isError, false, key);
        assert.deepEqual(got.structuredContent.records.map(r => r.id), [cfg.alex ? 'W20' : other.id], key);
        assert.equal(got.structuredContent.omitted, 2);
      }
    }
    rows = [first, {...first, id: [first.id]}, other];
    {
      const {DB} = database();
      const got = await call(repositories, DB, key, 'search', {query: 'river study'});
      assert.equal(got.isError, false, key);
      assert.equal(got.structuredContent.records.length, 2, key);
      assert.equal(got.structuredContent.omitted, 1);
    }
    rows = [first, structuredClone(first), other];
    const {DB} = database();
    const got = await call(repositories, DB, key, 'search', {query: 'river study'});
    assert.equal(got.structuredContent.records.length, 2, key);
    assert.equal(got.structuredContent.omitted, 1);
  }
});
