import {test} from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {createHmac} from "node:crypto";
import gateway, {makeHandler} from "./bundle.mjs?evidence";

const migration = readFileSync(new URL("./failure-evidence.sql", import.meta.url), "utf8");
const origin = "https://example.org";
const domain = "openscholarshipframework.org";
const digest = "a".repeat(64);
const linked = (mode="n", client="registry") => {
  const payload = ["v1", client, Math.floor(Date.now()/1000)+3600, digest, mode].join(".");
  return payload+"."+createHmac("sha256", "secret").update("link|"+payload).digest("hex");
};
function fixture(t, app=gateway) {
  const sql = new DatabaseSync(":memory:");
  t.after(()=>sql.close());
  sql.exec(migration);
  sql.exec(migration);
  sql.exec("CREATE TABLE account_opt_out(client TEXT,digest TEXT,PRIMARY KEY(client,digest))");
  const writes = [];
  // Execute the exact new SQL, including the preference check, against SQLite.
  const DB = {
    prepare(query) {
      return {bind: (...args) => {
        const statement = () => sql.prepare(query);
        return {query,args,all:async()=>({results:query.includes("failure_hourly") ? statement().all(...args) : []}),
          run:async()=>statement().run(...args)};
      }};
    },
    async batch(rows) {
      for (const row of rows) {
        if (row.query.includes("failure_hourly")) await row.run();
        else writes.push(row);
      }
    }
  };
  async function send(path="/mcp/registry", data, headers={}, method=data===undefined?"GET":"POST") {
    const pending = [];
    const reply = await app.fetch(new Request(origin+path, {method, headers:{"content-type":"application/json",...headers},
      body:data===undefined?undefined:JSON.stringify(data)}),
      {DB,QA_TOKEN:"qa",READ_TOKEN:"read",INGEST_TOKEN:"trusted",ACCOUNT_KEY:"secret"},
      {waitUntil:p=>pending.push(p)});
    await Promise.all(pending);
    return reply;
  }
  return {send,sql,writes,rows:()=>sql.prepare("SELECT * FROM failure_hourly ORDER BY evidence").all()};
}
const bad = {jsonrpc:"2.0",id:"private-id",method:"tools/call",
  params:{name:"osf_search",arguments:{query:"private query"}}};
const key = token=>({"x-osf-account-measurement":token});
test("unlinked callers stay unknown, unsigned automation hints never prove QA, signed QA is counted once", async t=>{
  const {send,writes,rows} = fixture(t);
  const bot={"user-agent":"OSF-regression-healthcheck/1.0"};
  for(const headers of [{...bot,authorization:"Bearer qa"},bot,{"x-user":"private","x-qa":"1"}])
    assert.equal((await send(undefined,bad,headers)).status,200);
  assert.deepEqual(writes.filter(w=>w.query.includes("INSERT INTO daily(")).map(w=>w.args.slice(-4)),
    [[0,0,1,0],[0,0,0,1],[1,0,0,0]]);
  assert.deepEqual(rows().map(r=>r.evidence),["automation_hint","unknown","verified_qa"]);
  for(const r of rows()){
    assert.equal(r.reason,"missing_kind");
    assert.equal(r.rpc_code,-32602);
    assert.equal(r.http_status,200);
    assert.equal(r.operation,"osf_search");
    assert.equal(r.rpc,"tools/call");
    assert.match(r.hour,/^\d{4}-\d\d-\d\dT\d\d:00:00Z$/);
  }
});
test("opt-in linked errors, 405 and RPC rejections keep evidence but no account credit or identifying data", async t=>{
  const {send,sql,writes,rows} = fixture(t);
  const h = key(linked());
  for(let i=0;i<2;i++)assert.equal((await send(undefined,undefined,h)).status,405);
  await send(undefined,bad,h);
  await send(undefined,{...bad,method:"private-method"},h);
  assert.equal(rows().length,3);
  assert.ok(rows().every(r=>r.evidence==="linked_account"));
  const refused=rows().find(r=>r.reason==="method_not_allowed");
  assert.equal(refused.events,2);
  assert.equal(refused.method,"GET");
  assert.equal(refused.rpc,"unknown");
  assert.equal(rows().find(r=>r.reason==="unknown_method").rpc,"other");
  for(const token of [linked()+"x",linked("n","codex")])await send(undefined,bad,key(token));
  sql.prepare("INSERT INTO account_opt_out VALUES('registry',?)").run(digest);
  await send(undefined,bad,h);
  await send(undefined,bad,key(linked("q")));
  assert.equal(rows().find(r=>r.evidence==="unknown").events,3);
  assert.equal(rows().find(r=>r.evidence==="verified_qa").events,1);
  assert.equal(writes.some(w=>w.query.includes("INSERT INTO account_daily")),false);
  assert.equal((await send("/stats")).status,401);
  const report=await (await send("/stats",undefined,{authorization:"Bearer read"})).json();
  assert.equal(report.failure_evidence.length,5);
  assert.doesNotMatch(JSON.stringify(report.failure_evidence),/private|a{64}|secret|digest|token/i);
});
test("authenticated Site only, no arbitrary labels or identities, opted-out account becomes unknown",async t=>{
  const {send,sql,rows}=fixture(t);
  const data={domain,client:"chatgpt-live",kind:"tool_call",success:false,accountDigest:digest,
    quality:{operation:"osf_fetch",outcome:"tool_error",latency:"lt250ms"},
    diagnostic:{reason:"record_unavailable",status:200,code:0},method:"private-method",rpc:"private-rpc"};
  const ingest=(x)=>send("/record",x,{authorization:"Bearer trusted"});
  assert.equal((await send("/record",data)).status,401);
  assert.equal(rows().length,0);
  await ingest(data);
  await ingest({...data,client:"chatgpt-editor-beta",diagnostic:undefined});
  assert.equal(rows().filter(r=>r.evidence==="native_account").length,2);
  sql.prepare("INSERT INTO account_opt_out VALUES(?,?)").run(data.client,digest);
  await ingest(data);
  await ingest({...data,client:"registry",evidence:"verified_qa"});
  assert.equal(rows().filter(r=>r.evidence==="unknown").length,2);
  assert.doesNotMatch(JSON.stringify(rows()),/private|a{64}/);
  await ingest({...data,success:true,quality:{...data.quality,outcome:"success"}});
  assert.equal(rows().length,4);
});
test("upstream exceptions preserve linked failure evidence and the original 503",async t=>{
  const {send,rows}=fixture(t,makeHandler(async()=>{throw Error("private")}));
  assert.equal((await send(undefined,bad,key(linked()))).status,503);
  assert.equal(rows()[0].evidence,"linked_account");
  assert.equal(rows()[0].reason,"upstream_network");
});

test("Beta protocol rejections preserve fixed status and reason, never untrusted details",async t=>{
  const {send,rows}=fixture(t);
  const sendBeta=(status,reason,outcome,code=0)=>send("/record",{
    domain,client:"chatgpt-editor-beta",kind:"protocol_request",success:false,
    quality:{operation:"other",outcome,latency:"lt250ms"},diagnostic:{reason,status,code},
    method:"POST",rpc:"initialize",evidence:"verified_qa"
  },{authorization:"Bearer trusted"});
  for(const args of [[500,"internal_error","unavailable"],[429,"http_rate_limit","rate_limited"],
      [401,"unauthorized","protocol_error"],[200,"unknown_method","protocol_error",-32601],
      [400,"private reason","protocol_error"],[400,["invalid_json"],"protocol_error"]])
    assert.equal((await sendBeta(...args)).status,202);
  const labels=rows().map(r=>r.reason).sort();
  assert.deepEqual(labels,["http_rate_limit","internal_error","unauthorized","unknown_method","unspecified"]);
  assert.ok(rows().every(r=>r.evidence==="unknown" && r.kind==="protocol_request"));
  assert.equal(rows().find(r=>r.reason==="unspecified").events,2);
});

test("bounded unknown-tool hints identify generic client mismatch without retaining arbitrary names",async t=>{
  const {send,writes,rows}=fixture(t);
  const reads=t.mock.method(globalThis,"fetch",async()=>{throw Error("unexpected provider read")});
  for(const [name,expected] of [["search","unknown_generic_search"],["fetch","unknown_generic_fetch"],["lookup","unknown_generic_lookup"],["record","unknown_generic_record"],["list_tools","unknown_discovery_name"],[null,"unknown_missing_name"],["private-unknown-invocation","other"]]){
    const res=await send(undefined,{jsonrpc:"2.0",id:1,method:"tools/call",params:{name,arguments:{private:"private-input"}}},{authorization:"Bearer qa"});
    const body=await res.json();
    assert.equal(body.error.code,-32602);assert.equal(body.error.data.reason,"unknown_tool");
    assert.deepEqual(body.error.data.availableTools.sort(),["osf_compare","osf_contributors","osf_fetch","osf_files","osf_search"]);
    assert.ok(rows().some(r=>r.reason==="unknown_tool"&&r.operation===expected&&r.evidence==="verified_qa"));
    assert.doesNotMatch(JSON.stringify([body,rows(),writes]),/private-unknown-invocation|private-input/);
  }
  const get=await send(undefined,undefined,{accept:"text/event-stream",authorization:"Bearer qa"});
  assert.equal(get.status,405);assert.equal(get.headers.get("allow"),"POST");assert.match((await get.json()).error,/POST JSON-RPC/);
  const plain=await send(undefined,undefined,{authorization:"Bearer qa"});
  assert.equal(plain.status,405);
  assert.ok(rows().some(r=>r.reason==="sse_not_supported"&&r.method==="GET"));assert.ok(rows().some(r=>r.reason==="method_not_allowed"&&r.method==="GET"));
  assert.equal(reads.mock.callCount(),0);
});
