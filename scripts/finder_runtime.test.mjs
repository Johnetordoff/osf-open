import assert from 'node:assert/strict';
import {test} from 'node:test';
import {boundedJSON, createDispatcher, makeTool, privateQuery, validate} from './finders/runtime.mjs';
import {citeRecord, createRecordCache, prepareDraft, readPair} from './finders/evidence.mjs';

test('declared and chunked size limits cancel the response even without Content-Length', async () => {
  for (const headers of [{}, {'Content-Length': '9'}]) {
    let cancelled = false;
    const body = new ReadableStream({
      start(controller) {
        controller.enqueue(Buffer.from('{"a"'));
        controller.enqueue(Buffer.from(':"x"}'));
      },
      cancel() { cancelled = true; }
    });
    await assert.rejects(boundedJSON(new Response(body, {headers}), 8), /too large/);
    assert.equal(cancelled, true);
  }
});

test('stream decoding accepts split Unicode at the exact byte limit', async () => {
  const bytes = Buffer.from('{"title":"海"}');
  const body = new ReadableStream({
    start(controller) {
      controller.enqueue(bytes.subarray(0, 11));
      controller.enqueue(bytes.subarray(11));
      controller.close();
    }
  });
  assert.deepEqual(await boundedJSON(new Response(body), bytes.length), {title: '海'});
});

test('both protocol variants retain discovery, notification and invalid request behavior', async () => {
  for (const zenodo of [false, true]) {
    const tool = makeTool('read', 'Read', 'Read metadata', {}, []);
    let calls = 0;
    const dispatch = createDispatcher({
      zenodo, serverInfo: {name: 'test'}, tools: [tool],
      invoke: () => ({count: ++calls}), errorMessage: () => 'failed'
    });
    const request = (method, params = {}, id = 0) => dispatch({jsonrpc: '2.0', id, method, params});
    const supported = (await request('server/discover')).result.supportedVersions;
    assert.equal(supported.length, zenodo ? 5 : 1);
    assert.equal((await request('initialize', {protocolVersion: 'unknown'})).result.protocolVersion, '2025-11-25');
    assert.equal(await dispatch({jsonrpc: '2.0', method: 'notifications/initialized'}), null);
    const resources = await request('resources/list');
    if (zenodo) assert.deepEqual(resources.result.resources, []);
    else assert.equal(resources.error.code, -32601);
    assert.equal((await request('tools/call', {name: 'unknown'})).error.code, -32602);
    assert.equal((await request('tools/call', {name: 'read'}, Infinity)).error.code, -32600);
    assert.equal(calls, 0);
    const {result} = await request('tools/call', {name: 'read'});
    assert.deepEqual(result.structuredContent, {count: 1});
    assert.deepEqual(JSON.parse(result.content[0].text), result.structuredContent);
  }
});

test('tool validation follows declared fields and blocks credential-like searches', () => {
  const tool = makeTool('read', 'Read', 'Read metadata', {
    id: {type: 'string', maxLength: 3},
    page: {type: 'integer', minimum: 1, maximum: 2},
    refresh: {type: 'boolean'}
  }, ['id']);
  validate(tool, {id: 'abc', page: 2, refresh: false});
  for (const args of [{}, {id: 'abc', page: 3}, {id: 'abcd'}, {id: 'a', refresh: 1}, {id: 'a', constructor: 'x'}])
    assert.throws(() => validate(tool, args));
  for (const query of ['  Bearer example', 'api-key: example', 'authorization=example', 'https://example.invalid'])
    assert.equal(privateQuery(query), true);
  assert.equal(privateQuery('token frequency'), false);
});

test('comparison checks both IDs before reading and refreshes aliases once', async () => {
  const ids = [], reads = [];
  function normalize(id) {
    ids.push(id);
    if (id === '?') throw new Error('invalid');
    return id.replace(/^doi:/, '');
  }
  const read = (id, refresh) => {
    reads.push({id, refresh});
    return {value: {id}, lookup: {cacheHit: false}};
  };
  await assert.rejects(readPair({first: 'A', second: '?'}, normalize, read), /invalid/);
  assert.deepEqual(reads, []);
  const pair = await readPair({first: 'doi:A', second: 'a', refresh: true}, normalize, read);
  assert.deepEqual(ids, ['A', '?', 'doi:A', 'a']);
  assert.deepEqual(reads, [{id: 'A', refresh: true}]);
  assert.deepEqual(pair.first, pair.second);
});

test('cache bounds apply to UTF-8 bytes and receipts keep the original retrieval time', async () => {
  let tick = 100;
  const cache = createRecordCache({now: () => tick, maxBytes: 4});
  await cache.get('a', () => 'é');
  tick++;
  const hit = await cache.get('a', () => assert.fail('unnecessary load'));
  assert.equal(hit.lookup.retrievedAt, new Date(100).toISOString());
  assert.equal(hit.lookup.ageMs, 1);
  await cache.get('b', () => '海');
  assert.equal((await cache.get('b', () => '海')).lookup.cacheHit, false);
});

test('draft and citation formatting agree after normalization and preserve the source', () => {
  const record = {id: 'A', title: 'Title', authors: ['Author'], authorCount: 4, date: '2024'};
  const draft = prepareDraft({creators: [' Author '], title: ' Title '})(record, 'Example');
  assert.deepEqual(draft.changedFields, []);
  assert.equal(draft.source.citation.creatorCount, 4);
  assert.equal(draft.draft.creatorCount, 1);
  assert.equal(draft.apaStyleDraft, citeRecord(record, 'Example', 'apa').citation);
  assert.throws(() => prepareDraft({notes: '  Bearer example'}), /invalid/);
});
