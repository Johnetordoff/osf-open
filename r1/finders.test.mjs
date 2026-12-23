// Offline checks for the 187 R1 university Finders. No network: fetch is stubbed.
// Run from the repository root: node --test r1/finders.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, mkdtempSync, rmSync} from 'node:fs';
import {spawn, execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createDispatcher} from '../scripts/finders/runtime.mjs';
import {clean, repositoryOptions} from '../scripts/finders/repository.mjs';
import {affiliationProvider, rorId} from '../scripts/finders/affiliation.mjs';

const campuses = JSON.parse(readFileSync(new URL('../analytics/finder_cases/campus.json', import.meta.url)))
  .filter(c => c.campus);

function item(doi, title, ror, {state = 'findable', scheme = 'ROR', contributor = false} = {}) {
  const person = {name: 'Example, Author', affiliation: [{name: 'Example', affiliationIdentifier: 'https://ror.org/' + ror, affiliationIdentifierScheme: scheme}]};
  return {type: 'dois', id: doi, attributes: {
    doi, state, titles: [{title}], publicationYear: 2024, publisher: 'Example Repository',
    creators: contributor ? [{name: 'Other, Person'}] : [person], contributors: contributor ? [person] : []
  }};
}

function client(campus) {
  const provider = {key: 'r1', name: campus.name, institution: campus.name, rors: [campus.ror],
    idHelp: 'A DOI.', interval: 0};
  const dispatch = createDispatcher(repositoryOptions(affiliationProvider(provider)));
  return async (operation, args) => (await dispatch({jsonrpc: '2.0', id: 1, method: 'tools/call',
    params: {name: 'r1_' + operation, arguments: args}})).result;
}

test('campus routes: 187 distinct schools with valid ROR IDs and a known record', () => {
  assert.equal(campuses.length, 187);
  assert.equal(new Set(campuses.map(c => c.ror)).size, 187);
  for (const c of campuses) {
    assert.equal(rorId(c.ror), c.ror, c.name);
    assert.match(c.id, /^dc:10\./, c.name);
  }
  assert.equal(rorId('https://ror.org/05BNH6R87'), '05bnh6r87');
  assert.equal(rorId('05bnh6r8'), null);
  assert.equal(rorId('https://example.org/05bnh6r87'), null);
});

test('every campus keeps its own known record and drops another campus\'s', async t => {
  const urls = [];
  let response;
  t.mock.method(globalThis, 'fetch', async url => { urls.push(String(url)); return Response.json(response); });
  for (const [i, c] of campuses.entries()) {
    // Some known records list several campuses; compare against one with a different DOI.
    let j = i + 1;
    while (campuses[j % campuses.length].id.toLowerCase() === c.id.toLowerCase()) j++;
    const other = campuses[j % campuses.length];
    const doi = c.id.slice(3).toLowerCase(), otherDoi = other.id.slice(3).toLowerCase();
    const call = client(c);

    response = {data: [item(doi, c.title, c.ror), item(otherDoi, other.title, other.ror)], meta: {total: 2}};
    const found = (await call('search', {query: c.args.query, limit: 5})).structuredContent;
    assert.equal(found.count, 1, c.name);
    assert.equal(found.records[0].doi, doi);
    assert.equal(found.records[0].affiliation.ror, 'https://ror.org/' + c.ror);
    assert.equal(found.omittedCount, 1);
    const sent = new URL(urls.at(-1));
    assert.equal(sent.origin + sent.pathname, 'https://api.datacite.org/dois');
    assert.equal(sent.searchParams.get('affiliation-id'), c.ror);
    assert.equal(sent.searchParams.get('affiliation'), 'true');

    response = {data: item(doi, c.title, c.ror, {contributor: true})};
    const record = (await call('record', {id: 'https://doi.org/' + doi})).structuredContent;
    assert.equal(record.record.title, clean(c.title, 500), c.name);

    response = {data: item(otherDoi, other.title, other.ror)};
    assert.equal((await call('record', {id: otherDoi})).isError, true, c.name + ' accepted another campus');
  }
});

test('a second official ROR ID verifies, and search stays on the primary one', async t => {
  const extra = JSON.parse(readFileSync(new URL('./extra-ror.json', import.meta.url)));
  assert.deepEqual(Object.keys(extra).sort(), ['037', '115']);
  for (const [campus, more] of Object.entries(extra)) {
    const c = campuses.find(x => x.campus === campus);
    const provider = {key: 'r1', name: c.name, institution: c.name, rors: [c.ror, ...more], idHelp: 'A DOI.', interval: 0};
    const dispatch = createDispatcher(repositoryOptions(affiliationProvider(provider)));
    const call = async (op, args) => (await dispatch({jsonrpc: '2.0', id: 1, method: 'tools/call', params: {name: 'r1_' + op, arguments: args}})).result;
    const doi = '10.1234/second-' + campus;
    const urls = [];
    t.mock.method(globalThis, 'fetch', async url => { urls.push(new URL(String(url))); return Response.json(urls.length === 1
      ? {data: [item(doi, 'Second ID record', more[0])], meta: {total: 1}} : {data: item(doi, 'Second ID record', more[0])}); });
    const found = (await call('search', {query: 'health'})).structuredContent;
    assert.equal(found.count, 1, c.name);
    assert.equal(found.records[0].affiliation.ror, 'https://ror.org/' + more[0]);
    assert.equal(urls[0].searchParams.get('affiliation-id'), c.ror);
    assert.equal((await call('record', {id: doi + '-x'})).isError, true);
    t.mock.restoreAll();
  }
});

test('unverifiable records never count as matches', async t => {
  const c = campuses.find(x => x.name === 'Cornell University');
  const doi = c.id.slice(3).toLowerCase();
  const cases = [
    item(doi, c.title, c.ror, {state: 'registered'}),
    item(doi, c.title, c.ror, {scheme: 'GRID'}),
    {...item(doi, c.title, c.ror), id: '10.9999/other'},
    item(doi, '', c.ror)
  ];
  t.mock.method(globalThis, 'fetch', async () => Response.json({data: cases.shift()}));
  for (let i = 0; i < 4; i++) assert.equal((await client(c)('record', {id: doi})).isError, true);
  t.mock.method(globalThis, 'fetch', async () => Response.json({data: [item(doi, c.title, '052w4zt36')]}));
  assert.equal((await client(c)('search', {query: 'water'})).isError, true, 'all-omitted page must not look empty');
  t.mock.method(globalThis, 'fetch', async () => Response.json({data: [], meta: {total: 0}}));
  const empty = (await client(c)('search', {query: 'water'})).structuredContent;
  assert.equal(empty.count, 0);
  assert.equal(empty.hasMore, false);
});

test('private or malformed input makes no request', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => { throw new Error('unexpected request'); });
  const call = client(campuses[0]);
  for (const [op, args] of [
    ['search', {query: 'token: abc'}], ['search', {query: 'https://example.org'}],
    ['search', {query: 'a@b.example'}], ['search', {query: 'x', limit: 50}],
    ['record', {id: 'not a doi'}], ['record', {id: '10.1/x"y'}], ['compare', {first: '10.1234/a', second: '?'}]
  ]) assert.equal((await call(op, args)).isError, true, JSON.stringify(args));
  assert.equal(fetch.mock.callCount(), 0);
});

test('generated packages build and start over stdio', async () => {
  const out = join(mkdtempSync(join(tmpdir(), 'r1-')), 'dist');
  try {
    execFileSync('python3', ['-B', 'r1/build.py', '--output', out], {stdio: 'pipe'});
    const catalog = JSON.parse(readFileSync(join(out, '.claude-plugin/marketplace.json')));
    assert.equal(catalog.plugins.length, 187);
    assert.equal(new Set(catalog.plugins.map(p => p.name)).size, 187);
    for (const name of ['finder-for-cornell-university', 'finder-for-lsu', 'finder-for-yale-university']) {
      const child = spawn('node', [join(out, 'plugins', name, 'scripts/server.mjs')]);
      let text = '';
      child.stdout.on('data', d => { text += d; });
      child.stdin.end([
        {jsonrpc: '2.0', id: 1, method: 'initialize', params: {protocolVersion: '2025-11-25'}},
        {jsonrpc: '2.0', id: 2, method: 'tools/list'}
      ].map(m => JSON.stringify(m)).join('\n') + '\n');
      await new Promise(resolve => child.on('close', resolve));
      const [init, list] = text.trim().split('\n').map(l => JSON.parse(l));
      assert.match(init.result.serverInfo.title, /^Finder for /, name);
      assert.deepEqual(list.result.tools.map(x => x.name),
        ['r1_search', 'r1_record', 'r1_cite', 'r1_compare', 'r1_edit_draft']);
      assert.ok(list.result.tools.every(x => x.annotations.readOnlyHint));
    }
  } finally {
    rmSync(join(out, '..'), {recursive: true, force: true});
  }
});
