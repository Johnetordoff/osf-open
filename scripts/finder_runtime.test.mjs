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

test('modern list and call envelopes are complete without changing legacy responses', async () => {
  for (const zenodo of [false, true]) {
    const tool = makeTool('read', 'Read', 'Read metadata', {}, []);
    const serverInfo = {name: 'test', version: '1.0.0'};
    const dispatch = createDispatcher({zenodo, serverInfo, tools:[tool],
      invoke: (_tool, args) => { if (args?.reject) throw Error('private'); return {ok:true}; },
      errorMessage: () => 'invalid arguments'});
    const rpc = (method, params = {}) => dispatch({jsonrpc:'2.0', id:1, method, params});
    const meta = {_meta:{'io.modelcontextprotocol/protocolVersion':'2026-07-28',
      'io.modelcontextprotocol/clientCapabilities':{}}};
    const discover = (await rpc('server/discover')).result;
    assert.equal(discover.resultType, 'complete');
    assert.equal(discover.ttlMs, 0);
    assert.equal(discover.cacheScope, 'private');
    assert.deepEqual(discover._meta['io.modelcontextprotocol/serverInfo'], serverInfo);
    const modernList = (await rpc('tools/list', meta)).result;
    assert.equal(modernList.resultType, 'complete');
    assert.equal(modernList.ttlMs, 0);
    assert.deepEqual(modernList.tools, [tool]);
    assert.deepEqual((await rpc('tools/list')).result, {tools:[tool]});
    for (const reject of [true, false]) {
      const call = {name:'read', arguments:{reject}};
      const modern = (await rpc('tools/call', {...meta, ...call})).result;
      assert.equal(modern.resultType, 'complete');
      assert.equal(Boolean(modern.isError), reject);
      const legacy = (await rpc('tools/call', call)).result;
      assert(!Object.hasOwn(legacy, 'resultType'));
      assert.deepEqual(legacy.content, modern.content);
    }
    if (zenodo) {
      for (const [method, key] of [['resources/list','resources'],['resources/templates/list','resourceTemplates'],['prompts/list','prompts']]) {
        const result = (await rpc(method, meta)).result;
        assert.equal(result.resultType,'complete');
        assert.deepEqual(result[key],[]);
        assert.deepEqual((await rpc(method)).result,{[key]:[]});
      }
    }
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
  // A no-op change to a truncated list cannot establish a complete author list.
  assert.equal(draft.draft.creatorCount, 4);
  assert.equal(draft.draftExports.bibtex, null);
  assert.equal(draft.apaStyleDraft, citeRecord(record, 'Example', 'apa').citation);
  assert.throws(() => prepareDraft({notes: '  Bearer example'}), /invalid/);
});

import {repositoryOptions, searchPage} from "./finders/repository.mjs";
import {dataCiteProvider} from "./finders/datacite.mjs";

const provider = {name:"PANGAEA",key:"pangaea",client:"pangaea.repository",
  prefix:"10.1594",origin:"https://api.datacite.org",interval:0,pattern:/^10\.1594\/pangaea\.\d{1,12}$/i,canonical:s=>s.toUpperCase(),titleOnly:true};
const id = "10.1594/PANGAEA.865017";
function fixture() {
  return {type:"dois", id, attributes:{state:"findable",doi:id,titles:[{title:"Fixture"}]},
    relationships:{client:{data:{id:provider.client,type:"clients"}}}};
}
function client(adapter = dataCiteProvider(provider)) {
  const dispatch = createDispatcher(repositoryOptions({...provider,...adapter}));
  return async (operation, args) => {
    const {result} = await dispatch({jsonrpc:"2.0",id:9,method:"tools/call",
      params:{name:"pangaea_"+operation,arguments:args}});
    return result;
  };
}

test("a genuinely empty page stays distinct from an unverifiable page", () => {
  const parse = x=>x;
  const empty = searchPage({rows:[],parse,total:0}, 1, 3);
  assert.equal(empty.hasMore, false);
  assert.equal(empty.count, 0);
  assert.throws(()=>searchPage({rows:[null,{},false],parse},1,3),/schema/);
  const ok = {id, title:"Fixture", url:"https://doi.org/"+id};
  const partial = searchPage({rows:[null,ok],parse},1,3);
  assert.equal(partial.hasMore,null);
  assert.equal(partial.omittedCount,1);
  assert.equal(searchPage({rows:[ok],parse,total:5},1,3).hasMore,true);
  assert.equal(searchPage({rows:[ok],parse,total:5},2,3).hasMore,false);
});

test("wrong account, mismatched DOI and inaccessible data cannot populate the record cache",async t=>{
  const call = client();
  const wrongAccount = fixture(), wrongId = fixture(), hidden = fixture();
  wrongAccount.relationships.client.data.id = "other.client";
  wrongId.attributes.doi = "10.1594/PANGAEA.23";
  hidden.attributes.state = "registered";
  const responses = [wrongAccount,wrongId,hidden,fixture()];
  const fetch = t.mock.method(globalThis,"fetch",async()=>Response.json({data:responses.shift()}));
  for (let i=0;i<3;i++) assert.equal((await call("record",{id})).isError,true);
  const good = (await call("record",{id})).structuredContent;
  assert.equal(good.record.id,id);
  assert.equal(good.record.authorCount,null);
  assert.equal(good.lookup.cacheHit,false);
  const alternate = (await call("record",{id:"https://doi.org/"+id.toLowerCase()})).structuredContent;
  assert.equal(alternate.lookup.cacheHit,true);
  assert.equal(fetch.mock.callCount(),4);
});

test("bad comparison and edit arguments perform zero lookups, including a fresh first ID",async t=>{
  const call = client();
  const fetch = t.mock.method(globalThis,"fetch",async()=>{throw new Error("unexpected request")});
  for (const [action,args] of [
    ["compare",{first:id,second:"?"}],
    ["cite",{id,format:null}],
    ["edit_draft",{id,changes:{url:"https://example.invalid"}}],
    ["edit_draft",{id,changes:{notes:"   Bearer example"}}],
    ["search",{query:"authorization: example"}],
    ["search",{query:"\u202eprivate"}],
    ["search",{query:"\u0000"}],
    ["search",{query:"\"\""}],
    ["record",{id,refresh:"yes"}]
  ]) assert.equal((await call(action,args)).isError,true);
  assert.equal(fetch.mock.callCount(),0);
});

test("unexpected hosts, methods and redirects are refused",async t=>{
  const fetch = t.mock.method(globalThis,"fetch",async()=>new Response(null,{
    status:302,headers:{location:"https://example.invalid"}}));
  for (const [url, method] of [
    ["https://example.invalid/","GET"],[provider.origin+"/dois","POST"],
    [provider.origin+"/dois","PUT"],[provider.origin+"/dois","GET"]
  ]) {
    const call = client({normalize:x=>x,record:request=>request(url,{method})});
    assert.equal((await call("record",{id})).isError,true);
  }
  assert.equal(fetch.mock.callCount(),1);
  assert.equal(fetch.mock.calls[0].arguments[1].redirect,"manual");
});

test("a search outage is not reported as a bad identifier or an empty result",async t=>{
  const replies = [404, 301, 404];
  t.mock.method(globalThis,"fetch",async()=>new Response(null,{status:replies.shift(),headers:{location:"https://example.invalid"}}));
  const call = client();
  const missing = await call("search",{query:"climate"});
  assert.equal(missing.isError,true);
  assert.match(missing.content[0].text,/search is not available right now/);
  assert.match((await call("search",{query:"climate"})).content[0].text,/maintenance/);
  assert.match((await call("record",{id})).content[0].text,/Check its identifier/);
});

test("oversized, unreadable and error responses are never served as cached metadata",async t=>{
  const call = client();
  const responses = [
    new Response("{}",{headers:{"content-length":"8000001"}}),
    new Response("broken JSON"), new Response(null,{status:404}),
    Response.json({data:fixture()})
  ];
  const fetch = t.mock.method(globalThis,"fetch",async()=>responses.shift());
  for (let i=0;i<3;i++) assert.equal((await call("record",{id})).isError,true);
  assert.equal((await call("record",{id})).structuredContent.record.id,id);
  assert.equal(fetch.mock.callCount(),4);
});

test("long Retry-After intervals suppress new work until the deadline and recover",async t=>{
  const call = client();
  let tick = 2000000;
  t.mock.method(Date,"now",()=>tick);
  const responses = [new Response(null,{status:503,headers:{"Retry-After":"90"}}),Response.json({data:fixture()})];
  const fetch = t.mock.method(globalThis,"fetch",async()=>responses.shift());
  assert.equal((await call("record",{id})).isError,true);
  tick+=89999;
  assert.equal((await call("record",{id,refresh:true})).isError,true);
  assert.equal(fetch.mock.callCount(),1);
  tick++;
  assert.equal((await call("record",{id})).structuredContent.record.id,id);
  assert.equal(fetch.mock.callCount(),2);
});


test("a comparison starts both lookups together and later requests keep their pace",async t=>{
  const starts = [], began = Date.now();
  t.mock.method(globalThis,"fetch",async url=>{
    starts.push(Date.now()-began);
    const doi = decodeURIComponent(new URL(url).pathname.slice(6)), row = fixture();
    row.id = row.attributes.doi = doi;
    return Response.json({data:row});
  });
  const call = client({...dataCiteProvider(provider),interval:300});
  const results = await Promise.all([
    call("compare",{first:id,second:"10.1594/PANGAEA.1"}),
    call("record",{id:"10.1594/PANGAEA.2"}), call("record",{id:"10.1594/PANGAEA.3"})
  ]);
  assert(results.every(r=>!r.isError));
  assert.equal(starts.length,4);
  assert(starts[1]<200,"the first pair should not wait");
  assert(starts[2]>=290 && starts[3]>=590,"the sustained rate stays bounded: "+starts);
});

test("a cooldown stops lookups that are already queued",async t=>{
  const fetch = t.mock.method(globalThis,"fetch",async()=>new Response(null,{status:429}));
  const call = client({...dataCiteProvider(provider),interval:100});
  const results = await Promise.all([1,2,3,4].map(n=>call("record",{id:"10.1594/PANGAEA."+n})));
  assert(results.every(r=>r.isError));
  assert.equal(fetch.mock.callCount(),2);
});

test("a slow lookup does not hold up other replies, and every reply is sent before exit",async()=>{
  const {spawn} = await import("node:child_process");
  const code = `import {serve} from ${JSON.stringify(new URL("./finders/runtime.mjs",import.meta.url).href)};
    await serve({serverInfo:{name:"t"},errorMessage:()=>"x",
      tools:[{name:"slow",inputSchema:{}}],invoke:()=>new Promise(r=>setTimeout(r,300,{ok:true}))});`;
  const child = spawn(process.execPath,["--input-type=module","-e",code],{stdio:["pipe","pipe","inherit"]});
  child.stdin.end([{id:1,method:"tools/call",params:{name:"slow"}},{id:2,method:"ping"}]
    .map(m=>JSON.stringify({jsonrpc:"2.0",...m})+"\n").join(""));
  let out = "";
  for await (const chunk of child.stdout) out += chunk;
  assert.deepEqual(out.trim().split("\n").map(x=>JSON.parse(x).id),[2,1]);
});
