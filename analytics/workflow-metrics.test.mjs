import {test} from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {createHmac} from "node:crypto";
import {readFileSync} from "node:fs";
import {makeHandler} from "./collector.mjs";
import {makeHandler as bundle} from "./bundle.mjs";
import {createWorkflowReporter} from "./workflow-client.mjs";
import {finderRoutes} from "./finder-routes.mjs";
import dashboard from "./dashboard.mjs";
const base="https://fixture.test",secret="fixture-key",id="a".repeat(64);
const token=(qa=false,client="claude",digest=id)=>{
 const p=["v1",client,Math.floor(Date.now()/1000)+3600,digest,qa?"q":"n"].join(".");
 return p+"."+createHmac("sha256",secret).update("link|"+p).digest("hex");
};
const mk=(enabled=true,migrated=true,handler=makeHandler)=>{
 const db=new DatabaseSync(":memory:");
 for(const p of ["schema.sql","plugin-metrics.sql","failure-evidence.sql","plugin-feedback.sql","success-evidence.sql",...(migrated?["workflow-metrics.sql"]:[])])db.exec(readFileSync(new URL(p,import.meta.url),"utf8"));
 const env={ACCOUNT_KEY:secret,QA_TOKEN:"qa",READ_TOKEN:"read",USAGE_WORKFLOW:enabled?"1":"0",
 DB:{prepare:sql=>{const f=args=>({bind:(...a)=>f(a),run:async()=>db.prepare(sql).run(...args),all:async()=>({results:db.prepare(sql).all(...args)})});return f([])}}};
 const app=handler(()=>{throw Error("No upstream calls allowed");});
 const send=(path,report,auth=token(),extra={})=>app.fetch(new Request(base+path,{method:"POST",headers:{"content-type":"application/json","x-osf-account-measurement":auth,...extra},body:JSON.stringify(report)}),env);
 const stats=async()=>{const r=await app.fetch(new Request(base+"/stats?days=7",{headers:{authorization:"Bearer read"}}),env);assert.equal(r.status,200);return r.json();};
 return {db,send,stats};
};
const summary=(steps,complete=true)=>({consent:true,steps,complete});
const route="/workflow-summary/claude";
test("server derives ordered conversion, counts completed, incomplete and no-search separately",async()=>{
 const f=mk();
 for(const [steps,complete] of [[["search","retrieve"],true],[["retrieve","search"],true],[["search","files"],true],[["search","retrieve"],false],[["edit","publish"],true]])assert.equal((await f.send(route,summary(steps,complete))).status,202);
 const result=await f.stats();
 assert.equal(result.workflow_source,"consented_client_report");
 assert.deepEqual(result.workflow_metrics.map(r=>r.conversion).sort(),["converted","incomplete","no_search","search_no_retrieval","search_no_retrieval"].sort());
 assert.ok(result.workflow_metrics.every(r=>r.reports===1));
 assert.doesNotMatch(JSON.stringify(result.workflow_metrics),/a{64}/);
 assert.deepEqual(f.db.prepare("pragma table_info(workflow_daily)").all().map(r=>r.name),["day","domain","plugin","client","sequence","conversion","traffic","reports"]);
});
test("only exact route, consented signed claim, fixed steps, no crawler or arbitrary data",async()=>{
 const f=mk();const plugin=Object.keys(finderRoutes)[0];
 assert.equal((await f.send("/finder/"+plugin+"/workflow-summary/claude",summary(["search","retrieve"]))).status,202);
 for(const [path,data,key,headers,status] of [
   [route,summary(["search"]),"bad",{},401],
   [route,summary(["search"]),token(false,"codex"),{},401],
   [route,{...summary(["search"]),consent:false},token(),{},400],
   [route,{...summary(["search"]),query:"PRIVATE"},token(),{},400],
   [route,summary(["PRIVATE"]),token(),{},400],
   [route,summary(["search","search"]),token(),{},400],
   [route,summary(["search","retrieve","search","retrieve","search","retrieve","search"]),token(),{},400],
   ["/finder/not-real/workflow-summary/claude",summary(["search"]),token(),{},404],
   [route,summary(["search"]),token(),{"user-agent":"Googlebot"},404],
   [route,summary(["search"]),token(),{origin:"https://foreign.test"},403]
 ])assert.equal((await f.send(path,data,key,headers)).status,status);
 const r=(await f.stats()).workflow_metrics;assert.equal(r.length,1);assert.equal(r[0].plugin,plugin);
});
test("QA separated, opted-out claim suppressed, missing migration and disabled metric unavailable",async()=>{
 const f=mk();
 assert.equal((await f.send(route,summary(["search","retrieve"]),token(true))).status,202);
 f.db.prepare("insert into account_opt_out values(?,?)").run("claude",id);
 assert.equal((await f.send(route,summary(["search","retrieve"]))).status,202);
 const rows=(await f.stats()).workflow_metrics;assert.equal(rows.length,1);assert.equal(rows[0].traffic,"qa");
 for(const scenario of [mk(false),mk(true,false)]){
  assert.equal((await scenario.send(route,summary(["search"]))).status,503);
  assert.equal((await scenario.stats()).workflow_metrics,null);
 }
});
test("client explicitly opts in, ignores failed or mismatched responses, sends once with only bounded vocabulary",async()=>{
 const f=mk(true,true,bundle),endpoint=base+route;
 const send=(url,opts)=>f.send(new URL(url).pathname,JSON.parse(opts.body),opts.headers["x-osf-account-measurement"]);
 const result={jsonrpc:"2.0",id:2,result:{content:[{type:"text",text:"PRIVATE RESULT"}]}};
 const r=createWorkflowReporter({consent:true,endpoint,accountToken:token(),send});
 assert.equal(r.observe("search",result,99),false);
 assert.equal(r.observe("retrieve",{...result,result:{...result.result,isError:true}},2),false);
 assert.equal(r.observe("search",result,2),true);
 assert.equal(r.observe("search",result,2),true);
 assert.equal(r.observe("retrieve",result,2),true);
 assert.deepEqual(await r.finish(),{sent:true});assert.deepEqual(await r.finish(),{sent:false});
 const disabled=createWorkflowReporter({endpoint,accountToken:token(),send});
 assert.equal(disabled.observe("search",result,2),false);assert.deepEqual(await disabled.finish(),{sent:false});
 const row=(await f.stats()).workflow_metrics[0];assert.equal(row.sequence,"search>retrieve");assert.equal(row.conversion,"converted");assert.equal(row.reports,1);
});
test("incomplete truncated client report not conversion; dashboard distinguishes missing and zero denominator",async t=>{
 const f=mk(),endpoint=base+route;
 let report;
 const r=createWorkflowReporter({consent:true,endpoint,accountToken:token(),send:async(url,opts)=>{report=JSON.parse(opts.body);return f.send(new URL(url).pathname,report,opts.headers["x-osf-account-measurement"]);}});
 for(const s of ["search","retrieve","files","compare","edit","publish","search"])r.observe(s,{jsonrpc:"2.0",id:1,result:{content:[]}},1);
 assert.deepEqual(await r.finish(),{sent:true});assert.equal(report.complete,false);assert.equal(report.steps.length,6);
 const data=await f.stats();t.mock.method(globalThis,"fetch",async()=>Response.json(data));
 const html=await (await dashboard.fetch(new Request(base),{ANALYTICS_READ_TOKEN:"x"})).text();
 assert.match(html,/Opt-in workflow and search-to-retrieval conversion/);assert.match(html,/Not measured/);assert.match(html,/1 incomplete/);assert.match(html,/client-reported/i);
});
