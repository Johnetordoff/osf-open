import {test} from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {createHmac} from "node:crypto";
import {makeHandler} from "./collector.mjs";
import {makeHandler as bundledHandler} from "./bundle.mjs";
import dashboard from "./dashboard.mjs";
import {finderRoutes} from "./finder-routes.mjs";

const base="https://example.test", osf="openscholarshipframework.org";
const A="a".repeat(64), B="b".repeat(64);
const day=n=>new Date(Date.now()-n*86400000).toISOString().slice(0,10);
const read=(path)=>readFileSync(new URL(path,import.meta.url),"utf8");
function fixture({enabled=true,migration=true,handler=makeHandler}={}){
 const db=new DatabaseSync(":memory:");
 for(const path of ["schema.sql","plugin-metrics.sql","failure-evidence.sql","plugin-feedback.sql",...(migration?["success-evidence.sql"]:[])])db.exec(read(path));
 const env={READ_TOKEN:"read",INGEST_TOKEN:"write",QA_TOKEN:"qa",ACCOUNT_KEY:"test-only-key",USAGE_SUCCESS_EVIDENCE:enabled?"1":"0",
 DB:{prepare(sql){
   const wrap=params=>({bind:(...p)=>wrap(p),run:async()=>db.prepare(sql).run(...params),all:async()=>({results:db.prepare(sql).all(...params)}),first:async()=>db.prepare(sql).get(...params)});
   return wrap([]);
 },batch:async(stmts)=>{for(const s of stmts)await s.run();}}};
 const app=handler(async(_,opt)=>Response.json({jsonrpc:"2.0",id:JSON.parse(opt.body).id,result:{content:[{type:"text",text:"test result"}]}}));
 const hit=async(req)=>{
   const pending=[];const r=await app.fetch(req,env,{waitUntil:p=>pending.push(p)});
   await Promise.all(pending);return r;
 };
 const stats=async()=>{const res=await hit(new Request(base+"/stats?days=7",{headers:{authorization:"Bearer read"}}));assert.equal(res.status,200);return res.json();};
 const req=(path,headers={},name="osf_search",method="tools/call")=>new Request(base+path,{method:"POST",headers:{"content-type":"application/json",...headers},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params:{name,arguments:{query:"PRIVATE_FIXTURE_QUERY"}}})});
 const native=(digest,plugin)=>new Request(base+"/record",{method:"POST",headers:{authorization:"Bearer write"},body:JSON.stringify({domain:osf,client:"chatgpt-live",kind:"tool_call",success:true,accountDigest:digest,plugin,quality:{operation:"osf_fetch",outcome:"success",latency:"lt250ms"}})});
 return {db,env,hit,stats,req,native};
}
test("distinct and returning accounts use separate domain/client/source scopes and days",async()=>{
 const f=fixture();
 const put=f.db.prepare("INSERT INTO account_daily VALUES(?,?,?,?,?,?,?)");
 for(const [d,digest,calls] of [[day(1),A,5],[day(0),A,3],[day(0),B,2]])put.run(d,osf,"chatgpt-live",digest,"native","normal",calls);
 put.run(day(0),osf,"claude",A,"linked","normal",4);
 put.run(day(0),osf,"claude",A,"linked","qa",1);
 put.run(day(9),osf,"chatgpt-live",B,"native","normal",8);
 const {accounts}=await f.stats();
 const scopes=accounts.filter(r=>r.traffic==="normal");
 assert.equal(scopes.length,2);
 const native=scopes.find(r=>r.source==="native");
 assert.deepEqual([native.distinct_accounts,native.returning_accounts,native.account_calls],[2,1,10]);
 const linked=scopes.find(r=>r.source==="linked");
 assert.deepEqual([linked.distinct_accounts,linked.returning_accounts,linked.account_calls],[1,0,4]);
 assert.doesNotMatch(JSON.stringify(accounts),new RegExp(A+"|"+B));
});
test("successful evidence separates linked, native, opted-out, QA, crawler, unknown; no input retention",async()=>{
 const f=fixture();
 const sign=(msg)=>createHmac("sha256",f.env.ACCOUNT_KEY).update(msg).digest("hex");
 const payload=["v1","claude",Math.floor(Date.now()/1000)+3600,A,"n"].join(".");
 const token=payload+"."+sign("link|"+payload);
 await f.hit(f.req("/mcp/claude",{"x-osf-account-measurement":token}));
 await f.hit(f.req("/mcp/claude"));
 await f.hit(f.req("/mcp/claude",{authorization:"Bearer qa","user-agent":"Googlebot"}));
 await f.hit(f.req("/mcp/claude",{"user-agent":"Googlebot"}));
 await f.hit(f.native(B,"private-forged-plugin"));
 f.db.prepare("INSERT INTO account_opt_out VALUES(?,?)").run("chatgpt-live",B);
 await f.hit(f.native(B));
 await f.hit(f.req("/mcp/claude",{},"PRIVATE_TOOL","tools/list"));
 const result=await f.stats();
 assert.deepEqual(result.success_evidence.map(r=>r.evidence).sort(),["automation_hint","linked_account","native_account","unknown","unknown","verified_qa"].sort());
 assert.ok(result.success_evidence.every(r=>r.plugin===""));
 assert.doesNotMatch(JSON.stringify(result.success_evidence),/PRIVATE_FIXTURE_QUERY|private-forged-plugin|PRIVATE_TOOL|a{64}|b{64}/);
 const fields=f.db.prepare("PRAGMA table_info(success_evidence_daily)").all().map(r=>r.name);
 assert.deepEqual(fields,["day","domain","plugin","client","operation","evidence","events"]);
});
test("exact gateway route distinguishes plugins; arbitrary names become other",async()=>{
 const f=fixture(),keys=Object.keys(finderRoutes);
 const a=keys.find(x=>keys.some(y=>y!==x&&new URL(finderRoutes[x]).hostname===new URL(finderRoutes[y]).hostname));
 const b=keys.find(y=>y!==a&&new URL(finderRoutes[a]).hostname===new URL(finderRoutes[y]).hostname);
 assert.ok(a&&b);
 for(const k of [a,b])await f.hit(f.req("/finder/"+k+"/mcp/claude",{},"PRIVATE_OPTION"));
 const groups=(await f.stats()).success_evidence;
 assert.deepEqual(groups.map(x=>x.plugin).sort(),[a,b].sort());
 assert.ok(groups.every(x=>x.operation==="other"&&x.evidence==="unknown"));
 assert.doesNotMatch(JSON.stringify(groups),/PRIVATE_OPTION/);
});
test("missing or disabled measurement is unavailable and cannot break legacy successes",async()=>{
 for(const opt of [{migration:false},{enabled:false}]){
  const f=fixture(opt);
  assert.equal((await f.hit(f.req("/mcp/claude"))).status,200);
  const r=await f.stats();
  assert.equal(r.success_evidence,null);
  assert.equal(r.daily.find(x=>x.client==="claude").successes,1);
  assert.equal((await f.hit(new Request(base+"/stats"))).status,401);
 }
});
test("dashboard labels scope, returning accounts and unverified evidence",async t=>{
 const f=fixture();
 await f.hit(f.req("/mcp/claude"));
 const data=await f.stats();
 t.mock.method(globalThis,"fetch",async()=>Response.json(data));
 const page=await dashboard.fetch(new Request(base),{ANALYTICS_READ_TOKEN:"read"});
 const html=await page.text();
 assert.match(html,/Measured adoption and returning accounts/);
 assert.match(html,/at least two different UTC days/);
 assert.match(html,/not unique people/);
 assert.match(html,/Successful operations by source evidence/);
 assert.match(html,/Exact plugin unknown/);
});

test("rebuilt exact bundle provides source evidence and returning account counts",async()=>{
 const f=fixture({handler:bundledHandler});
 const put=f.db.prepare("INSERT INTO account_daily VALUES(?,?,?,?,?,?,?)");
 for(const d of [day(1),day(0)])put.run(d,osf,"chatgpt-live",A,"native","normal",1);
 await f.hit(f.req("/mcp/claude"));
 const r=await f.stats();
 assert.equal(r.accounts.find(x=>x.source==="native").returning_accounts,1);
 assert.deepEqual(r.success_evidence.map(x=>[x.client,x.operation,x.evidence,x.events]),[["claude","osf_search","unknown",1]]);
});
