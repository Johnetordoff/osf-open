import {test} from "node:test";
import assert from "node:assert/strict";
import worker from "./bundle.mjs?registry-validation";
test("registry production bundle: reject invalid inputs, recover exact typed public ID, keep fixtures excluded",async t=>{
 const writes=[]; const env={QA_TOKEN:"fixture",DB:{prepare(sql){return{bind(...params){return{sql,params,run:async()=>{},all:async()=>({results:[]})}}}},batch:async rows=>writes.push(...rows)}};
 let requests=[];t.mock.method(globalThis,"fetch",async url=>{requests.push(url);return Response.json({data:{id:"abc12",type:"nodes",attributes:{public:true,title:"Public fixture"}}});});
 async function rpc(method,params={},id=1){
  const jobs=[];const r=await worker.fetch(new Request("https://example.org/mcp/registry",{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer fixture"},body:JSON.stringify({jsonrpc:"2.0",id,method,params})}),env,{waitUntil:p=>jobs.push(p)}); await Promise.all(jobs); assert.equal(r.status,200);const body=await r.json();assert.equal(body.id,id);return body;
 }
 assert.ok((await rpc("initialize",{protocolVersion:"2025-11-25"})).result);
 assert.equal((await rpc("tools/list")).result.tools.length,5);
 assert.match((await rpc("tools/call",{name:"osf_fetch",arguments:{kind:"project"}})).error.message,/kind and identifier/);
 assert.match((await rpc("tools/call",{name:"osf_search",arguments:{query:"public"}})).error.message,/kind/);
 assert.equal((await rpc("tools/call",{name:"not_a_tool",arguments:{}})).error.code,-32602);
 assert.equal((await rpc("not_a_method")).error.code,-32601);
 assert.equal(requests.length,0);
 const valid=await rpc("tools/call",{name:"osf_fetch",arguments:{kind:"project",identifier:"https://api.osf.io/v2/nodes/abc12/"}});
 assert.equal(valid.result.isError,false);assert.equal(valid.result.structuredContent.id,"abc12");
 assert.deepEqual(requests,["https://api.osf.io/v2/nodes/abc12/"]);
 assert.ok(writes.filter(x=>x.sql.includes("INSERT INTO daily")).length>0);
 for(const row of writes.filter(x=>x.sql.includes("INSERT INTO daily")))assert.deepEqual(row.params.slice(-4),[0,0,1,0]);
 assert.ok(!JSON.stringify(writes).includes("abc12"));
});

// A separate module instance gives each workflow its own 15-call budget.
test("Registry healthcheck: all five tools recover with exact public links and zero adoption", async t => {
  const {default: gateway} = await import("./bundle.mjs?registry-workflow");
  const writes = [];
  const env = {DB: {
    prepare: sql => ({bind: (...params) => ({sql, params})}),
    batch: async rows => writes.push(...rows),
  }};
  const project = {id: "abc12", type: "nodes", attributes: {public: true, title: "Fixture title"}};
  const registration = {id: "reg12", type: "registrations", attributes: {
    public: true, date_registered: "2026-01-10",
  }};
  const preprint = {id: "paper_v1", type: "preprints", attributes: {
    public: true, date_published: "2026-01-28", prereg_links: ["10.17605/OSF.IO/REG12"],
  }};
  const file = {id: "1234567890abcdef12345678", type: "files", attributes: {
    provider: "osfstorage", name: "fixture.csv", kind: "file",
  }};
  const person = {type: "contributors", attributes: {unregistered_contributor: "Fixture contributor"}};
  const requests = [];
  let replies;
  t.mock.method(globalThis, "fetch", async (url, options) => {
    requests.push({url, method: options.method ?? "GET"});
    const next = replies.shift();
    return typeof next === "number"
      ? new Response("Private upstream response", {status: next})
      : Response.json({data: next});
  });

  let seq = 0;
  async function run(name, args, upstream, reason = null, rpcCode = 0) {
    const id = "fixture-request-" + (++seq);
    const pending = [];
    requests.length = writes.length = 0;
    replies = [...upstream];
    const response = await gateway.fetch(new Request("https://example.org/mcp/registry", {
      method: "POST",
      headers: {"content-type": "application/json", "user-agent": "OSF-regression-healthcheck/1.0"},
      body: JSON.stringify({jsonrpc: "2.0", id, method: "tools/call", params: {name, arguments: args}}),
    }), env, {waitUntil: job => pending.push(job)});
    await Promise.all(pending);
    const body = await response.json();
    assert.equal(response.status, 200);
    assert.equal(body.jsonrpc, "2.0");
    assert.equal(body.id, id);
    assert.equal(requests.length, upstream.length, name + " unexpected retry or missing public read");
    for (const {url, method} of requests) {
      assert.equal(method, "GET");
      assert.equal(new URL(url).origin, "https://api.osf.io");
    }

    // Each MCP call, even a two-read comparison, gets exactly one quality receipt.
    const rows = table => writes.filter(row => row.sql.includes("INSERT INTO " + table + "("))
      .map(row => row.params.slice(2));
    const outcome = rpcCode ? "protocol_error" : reason ? "tool_error" : "success";
    assert.deepEqual(rows("daily"), [["registry", "tool_call", 0, 0, 0, 1]]);
    assert.deepEqual(rows("quality_daily").map(([client, operation, result, , traffic]) =>
      [client, operation, result, traffic]), [["registry", name, outcome, "crawler"]]);
    assert.deepEqual(rows("error_daily"), reason ? [["registry", name, "crawler", reason, rpcCode, 200]] : []);
    assert.equal(rows("failure_hourly").length, reason ? 1 : 0);
    assert.equal(writes.length, reason ? 4 : 2);
    assert.doesNotMatch(JSON.stringify(writes), /fixture|abc12|reg12|paper_v1|1234567890abcdef|private upstream/i);
    assert.doesNotMatch(JSON.stringify(body), /Private upstream response/);
    if (rpcCode) {
      assert.equal(body.error.code, rpcCode);
      assert.equal(body.error.data.reason, reason);
      assert.equal(body.result, undefined);
      return;
    }
    assert.equal(body.error, undefined);
    assert.equal(body.result.isError, Boolean(reason));
    if (reason) {
      assert.equal(body.result._meta.diagnosticReason, reason);
      assert.equal(body.result.structuredContent, undefined);
      return;
    }
    assert.deepEqual(JSON.parse(body.result.content[0].text), body.result.structuredContent);
    return body.result.structuredContent;
  }

  const keywords = {query: "Fixture title", limit: 1};
  await run("osf_search", {...keywords, kind: "nodes"}, [], "invalid_kind", -32602);
  const search = await run("osf_search", {...keywords, kind: "project"}, [[project]]);
  const [hit] = search.results;
  assert.equal(hit.api_url, "https://api.osf.io/v2/nodes/abc12/");
  const target = {kind: hit.kind, identifier: hit.api_url};
  await run("osf_fetch", {kind: "project"}, [], "invalid_params", -32602);
  await run("osf_fetch", target, [404], "record_unavailable");
  await run("osf_fetch", target, [{...project, id: "xyz34"}], "record_mismatch");
  const record = await run("osf_fetch", target, [project]);
  assert.equal(record.id, hit.id);
  assert.equal(requests[0].url, hit.api_url);

  await run("osf_files", {...target, folder_id: "bad"}, [], "invalid_params", -32602);
  await run("osf_files", target, [project, 403], "record_unavailable");
  const files = await run("osf_files", target, [project, [file]]);
  assert.equal(files.results[0].name, file.attributes.name);
  assert.equal(new URL(requests[1].url).pathname, "/v2/nodes/abc12/files/osfstorage/");

  await run("osf_contributors", target, [project, 410], "record_unavailable");
  const people = await run("osf_contributors", target, [project, [person]]);
  assert.equal(people.results[0].name, "Fixture contributor");
  assert.equal(new URL(requests[1].url).pathname, "/v2/nodes/abc12/contributors/");

  const pair = {registration: "10.17605/OSF.IO/REG12", preprint: "https://api.osf.io/v2/preprints/paper_v1/"};
  await run("osf_compare", pair, [401], "record_unavailable");
  await run("osf_compare", pair, [registration, 404], "record_unavailable");
  const comparison = await run("osf_compare", pair, [registration, preprint]);
  assert.deepEqual(requests.map(row => row.url), ["https://api.osf.io/v2/registrations/reg12/", pair.preprint]);
  assert.equal(comparison.link_status, "explicit");
  assert.equal(comparison.publication_minus_registration_days, 18);
});

// The same public hit must be safe to reuse on all three HTTP surfaces.
for (const [surface, module, route] of [
  ["legacy", "../chatgpt/worker.mjs", "/mcp"],
  ["Study Ledger", "../study-ledger/chatgpt/worker.mjs", "/mcp"],
  ["Registry", "./bundle.mjs?conflicting-hits", "/mcp/registry"],
]) {
  test(surface + ": reject collection URLs before any upstream call", async t => {
    const {default: adapter} = await import(module);
    const reads = t.mock.method(globalThis, "fetch", async () => new Response(null, {status:404}));
    for (const path of ["preprints", "registries/", "registrations/"]) {
      const reply = await invoke(adapter, route, "osf_fetch", {kind:"project", identifier:"https://osf.io/" + path});
      assert.ok(reply.result?.isError || reply.error?.code === -32602);
    }
    assert.equal(reads.mock.callCount(), 0);
  });

  test(surface + ": quarantine conflicting hits and preserve exact-version citations and files", async t => {
    const {default: adapter} = await import(module);
    const good = {type:"preprints", id:"paper_v2", attributes:{public:true, title:"Fixture", doi:"10.1234/test"}};
    const other = {...good, id:"paper_v1"};
    const file = {id:"abc123".repeat(4), type:"files", attributes:{provider:"osfstorage", name:"data.csv", kind:"file"}};
    let response;
    const reads = t.mock.method(globalThis, "fetch", async url =>
      Response.json({data:url.includes("/files/") ? [file] : response}));
    const search = limit => invoke(adapter, route, "osf_search", {kind:"preprint", query:"Fixture", limit});
    for (const patch of [{public:false}, {embargoed:true}, {withdrawn:true}, {date_withdrawn:"2026-01-01"},
                         {doi:"10.1234/other"}, {title:"Wrong title"}]) {
      const conflict = {...other, id:"PAPER_V1", attributes:{...other.attributes, ...patch}};
      response = [other, conflict, good, good];
      const page = (await search(4)).result.structuredContent;
      assert.deepEqual(page.results.map(r => r.id), ["paper_v2"]);
      assert.equal(page.omitted, 3);
    }
    response = [{...other, attributes:{withdrawn:true}}, other];
    assert.equal((await search(2)).result.isError, true);
    response = [other, {...other, attributes:{public:false}}];
    assert.equal((await search(1)).result.isError, true);
    response = [good, other];
    const [hit, previous] = (await search(2)).result.structuredContent.results;
    assert.equal(previous.id, "paper_v1");
    response = good;
    const detail = (await invoke(adapter, route, "osf_fetch", hit.lookup)).result.structuredContent;
    assert.deepEqual([detail.id, detail.doi, detail.url], ["paper_v2", "10.1234/test", "https://osf.io/paper_v2/"]);
    const files = (await invoke(adapter, route, "osf_files", hit.lookup)).result.structuredContent;
    assert.equal(files.id, hit.id);
    assert.equal(files.results[0].name, "data.csv");
    assert.equal(reads.mock.callCount(), 12);
    assert.match(reads.mock.calls.at(-1).arguments[0], /\/preprints\/paper_v2\/files\/osfstorage\//);
  });
}

async function invoke(adapter, route, name, args) {
  const pending = [];
  const request = new Request("https://example.org" + route, {
    method:"POST", headers:{"content-type":"application/json", "user-agent":"OSF-regression-healthcheck/1.0"},
    body:JSON.stringify({jsonrpc:"2.0", id:1, method:"tools/call", params:{name, arguments:args}}),
  });
  const db = {prepare:sql => ({bind:(...params) => ({sql,params})}), batch:async () => {}};
  const reply = await adapter.fetch(request, {DB:db}, {waitUntil:job => pending.push(job)});
  await Promise.all(pending);
  assert.equal(reply.status, 200);
  return reply.json();
}
