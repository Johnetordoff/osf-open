import {test} from "node:test";
import assert from "node:assert/strict";
import {runRegistryChecks} from "./checks.mjs";
import {runFrameworkGroup, checkIntegration} from "./framework.mjs";

const at = Date.UTC(2026,11,26,12,4);
// At :04 this runs a page, two gateway clients, then the legacy Pages client.
const clients = ["chatgpt","chatgpt-live","claude","claude-duet","codex","cursor","vscode","antigravity"];
const tools = ["osf_search","osf_fetch","osf_contributors","osf_files","osf_compare"].map(name => ({
  name, annotations:{readOnlyHint:true,destructiveHint:false}, inputSchema:{type:"object"}
}));

function fixture() {
  const rows = [], calls = [];
  const DB = {
    hold:null,
    prepare(sql) {
      if (sql.includes("FROM osf_provider_hold")) return {bind:() => ({first:async () => DB.hold})};
      // An interrupted registry check must not replace either complete snapshot.
      assert.match(sql,/INSERT INTO framework_check_history/);
      return {bind:(...args) => ({run:async () => rows.push(args)})};
    },
  };
  return {DB,rows,calls};
}

const ok = {id:"4827u",kind:"project",withdrawn:false,title:"Example"};
function success(record = ok) {
  return {isError:false,structuredContent:record,content:[{type:"text",text:JSON.stringify(record)}]};
}
const fail = reason => ({isError:true,_meta:{diagnosticReason:reason,detail:"private"}});
function respond(state, record, pageStatus=200) {
  return async req => {
    if (req.method === "GET") return new Response("OK",{status:pageStatus});
    const {id,method} = await req.json();
    if (method === "tools/list") return Response.json({jsonrpc:"2.0",id,result:{tools}});
    state.calls.push(new URL(req.url).pathname);
    const result = record();
    return result instanceof Response ? result : Response.json({jsonrpc:"2.0",id,result});
  };
}

test("one provider error stops the group, leaves deferred rows and permits a new window",async t => {
  const external = t.mock.method(globalThis,"fetch");
  for (const [failure,status,reason] of [
    [() => fail("upstream_network"),200,"content"],
    [() => fail("upstream_http"),200,"content"],
    [() => fail("upstream_503"),200,"content"],
    [() => fail("provider_cooldown"),200,"content"],
    [() => fail("tool_rate_limit"),200,"content"],
    [() => ({isError:true,_meta:{upstreamStatus:503}}),200,"content"],
    [() => new Response(null,{status:429}),429,"http"],
    [() => new Response(null,{status:503}),503,"http"],
    [() => {throw Error("private");},0,"network"],
  ]) {
    const state = fixture();
    const send = respond(state,failure);
    external.mock.mockImplementation(send);
    await runFrameworkGroup(send,state,clients,at);
    assert.deepEqual(state.calls,["/mcp/chatgpt"]);
    assert.deepEqual(state.rows.map(([name,,,phase,status,reason]) => [name,phase,status,reason]),[
      ["projects-readiness","page",200,"pass"],
      ["chatgpt","record",status,reason],
      ["codex","record",0,"unverified"],
      ["study-ledger-pages","record",0,"unverified"],
    ]);
    assert.doesNotMatch(JSON.stringify(state.rows),/private/);
    const healthy = respond(state,success,503);
    external.mock.mockImplementation(healthy);
    await runFrameworkGroup(healthy,state,clients,at+3600000);
    assert.deepEqual(state.rows.slice(4).map(row=>row[5]),["http","pass","pass","pass"]);
    assert.equal(state.calls.length,4);
  }
});

test("record-specific failures remain independent and never pass on HTTP 200 alone",async t => {
  const state = fixture();
  const send = respond(state,() => state.calls.length === 1 ? fail("record_unavailable")
    : state.calls.length === 2 ? success({...ok,id:"wrong"}) : success());
  t.mock.method(globalThis,"fetch",send);
  await runFrameworkGroup(send,state,clients,at);
  assert.deepEqual(state.rows.map(row => row[5]),["pass","content","content","pass"]);
});

test("scheduled registry interruptions leave only the actual private receipt",async () => {
  for (const [failure,status,reason] of [
    [() => fail("upstream_http"),200,"content"],
    [() => fail("upstream_network"),200,"content"],
    [() => fail("provider_cooldown"),200,"content"],
    [() => new Response(null,{status:503}),503,"http"],
    [() => new Response(null,{status:504}),504,"http"],
    [() => {throw Error("private");},0,"network"],
  ]) {
    const state = fixture();
    await runRegistryChecks(respond(state,failure),state,at);
    assert.equal(state.calls.length,1);
    assert.equal(state.rows.length,1);
    assert.equal(state.rows[0][0],"native-registry-osf_search-unavailable");
    assert.deepEqual(state.rows[0].slice(3),["adapter",status,reason]);
  }
});

test("a shared hold blocks registry, gateway and legacy record calls until expiry",async t => {
  let now = Date.now()-120000;
  t.mock.method(Date,"now",() => now);
  const state = fixture();
  const send = respond(state,success);
  t.mock.method(globalThis,"fetch",send);
  state.DB.hold = {until_ms:now+60000,status:503,source:"provider"};
  await runFrameworkGroup(send,state,clients,at);
  assert.deepEqual(state.rows.map(row=>row[5]),["pass","unverified","unverified","unverified"]);
  const legacy = await checkIntegration("study-ledger-pages",send,state);
  assert.deepEqual(legacy,{name:"study-ledger-pages",phase:"record",status:0,reason:"unverified"});
  await runRegistryChecks(send,state,at);
  assert.equal(state.rows.length,5);
  assert.equal(state.rows[4][0],"native-registry-osf_search-deferred");
  assert.deepEqual(state.rows[4].slice(3),["adapter",0,"unverified"]);
  assert.equal(state.calls.length,0);
  now += 60001;
  await runFrameworkGroup(send,state,clients,at+3600000);
  assert.deepEqual(state.rows.slice(5).map(row=>row[5]),["pass","pass","pass","pass"]);
  assert.equal(state.calls.length,3);
});
