import test from "node:test";
import assert from "node:assert/strict";
import {finderSources,maintenanceHandler,readFinderSources} from "./finder-maintenance-candidate.mjs";
const now=Date.parse("2026-12-20T06:00:00Z"),secret="a".repeat(64);
function fakeDb(){
 let calls=[];
 const db={prepare(sql){return {bind(...args){calls.push({sql,args});return {async all(){return {results:sql.includes("finder_qa")?[{outcome:"success",calls:4},{outcome:"error",calls:1}]:[]}}};}};},async batch(stmts){return stmts.map(()=>({success:true,meta:{changes:0}}));}};
 return {db,calls};
}
function req(path,method="GET",auth=secret){return new Request("https://finder.test"+path,{method,headers:{"x-finder-service-auth":auth}});}
test("private staging metrics use separate QA, never synthetic public zero",async()=>{
 const {db,calls}=fakeDb(),handle=maintenanceHandler("earthdata",{clock:()=>now});
 const env={DB:db,FINDER_MAINTENANCE_SECRET:secret,FINDER_MODE:"staging"};
 let result=await handle(req("/internal/finder-metrics","GET","b".repeat(64)),env);
 assert.equal(result.status,403);assert.equal(calls.length,0);
 result=await handle(req("/internal/finder-metrics","POST"),env);assert.equal(result.status,405);assert.equal(calls.length,0);
 result=await handle(req("/internal/finder-metrics"),env);
 assert.equal(result.status,200);
 const value=await result.json();assert.deepEqual(value.qa,{successes:4,errors:1});
 assert.equal(value.public_quality,null);assert.equal(value.consented_monthly_accounts,null);
 assert.deepEqual(calls[0].args,["earthdata","2026-11-16","2026-12-20"]);
 assert.match(calls[0].sql,/owner_private_qa/);
 assert.equal(await handle(req("/mcp"),env),null);
});
test("retention is POST-only and uses strict 35-day horizon",async()=>{
 const {db,calls}=fakeDb(),handle=maintenanceHandler("osti",{clock:()=>now});
 const env={DB:db,FINDER_MAINTENANCE_SECRET:secret,FINDER_MODE:"staging"};
 assert.equal((await handle(req("/internal/finder-retention"),env)).status,405);
 assert.equal(calls.length,0);
 const result=await handle(req("/internal/finder-retention","POST"),env);
 assert.equal(result.status,200);assert.equal((await result.json()).account_rows_deleted,0);
 assert.match(calls[0].sql,/DELETE FROM finder_account_day WHERE day</);assert.deepEqual(calls[0].args,["2026-11-16"]);
 assert.match(calls[1].sql,/DELETE FROM finder_measure_preferences WHERE expires_ms<=/);assert.deepEqual(calls[1].args,[now]);
});
test("dashboard calls only registered origins, drops arbitrary fields, fails unknown",async()=>{
 const env={};
 for(const s of finderSources){env["FINDER_"+s.env+"_MAINTENANCE_SECRET"]=secret;env["FINDER_"+s.env+"_SITE_SERVICE_TOKEN"]="fixture-service";}
 const results=await readFinderSources(env,{fetcher:async(url,opts)=>{
  const s=finderSources.find(x=>url===x.origin+"/internal/finder-metrics");
  assert.ok(s);assert.equal(opts.redirect,"error");assert.equal(opts.headers["x-finder-service-auth"],secret);
  assert.equal(opts.headers["OAI-Sites-Authorization"],"Bearer fixture-service");
  if(s.key==="osti")return new Response("",{status:503});
  return Response.json({product:s.key,kind:"metrics",checked_at:new Date(now).toISOString(),mode:"staging",qa:{successes:2,errors:0,unsafe:"do not expose"},public_quality:[{invalid:"do not expose"}],consented_monthly_accounts:null,raw_email:"never relay"});
 }});
 assert.equal(results.length,3);assert.equal(results[2].status,"unknown");
 assert.deepEqual(results[0].qa,{successes:2,errors:0});
 assert.equal(results[0].public_quality,null);assert.equal(results[0].consented_monthly_accounts,null);
 assert.ok(!JSON.stringify(results).includes("never relay"));assert.ok(!JSON.stringify(results).includes("do not expose"));
});
test("missing credentials means unknown and no fetch",async()=>{
 const results=await readFinderSources({}, {fetcher:()=>{throw Error("must not call")}});
 assert.equal(results.length,3);assert.ok(results.every(r=>r.status==="unknown"&&r.qa===null));
});


test("production round trip recognizes the deployed 1-4.99s bucket and deduplicates monthly accounts", async()=>{
 const {DatabaseSync}=await import("node:sqlite");
 const db=new DatabaseSync(":memory:");
 db.exec(`CREATE TABLE finder_qa(day,product,operation,outcome,latency,traffic,calls);
 CREATE TABLE finder_public_quality(day,product,operation,outcome,latency,traffic,calls);
 CREATE TABLE finder_account_day(day,product,month,account_digest);
 CREATE TABLE finder_measure_preferences(preference_digest,expires_ms);
 INSERT INTO finder_qa VALUES('2026-12-20','earthdata','record','success','1-4.99s','owner_private_qa',5);
 INSERT INTO finder_public_quality VALUES('2026-12-20','earthdata','record','success','1-4.99s','consented',3);
 INSERT INTO finder_account_day VALUES('2026-12-19','earthdata','2026-12','fixture-a'),('2026-12-20','earthdata','2026-12','fixture-a'),('2026-12-20','earthdata','2026-12','fixture-b'),('2026-11-15','earthdata','2026-11','expired'),('2026-11-16','earthdata','2026-11','boundary');
 INSERT INTO finder_measure_preferences VALUES('expired',1797746399999),('active',1797746401000);`);
 const DB={prepare(sql){const st=db.prepare(sql);let args=[];return {bind(...values){args=values;return this},async all(){return {results:st.all(...args)}},async run(){return {success:true,meta:{changes:Number(st.run(...args).changes)}}}}},async batch(stmts){return Promise.all(stmts.map(s=>s.run()))}};
 const handler=maintenanceHandler("earthdata",{clock:()=>now});
 const env={DB,FINDER_MODE:"production",FINDER_OWNER_EMAIL:"owner@example.test",FINDER_ACCOUNT_SALT:secret,FINDER_MAINTENANCE_SECRET:secret};
 const response=await handler(req("/internal/finder-metrics"),env);
 assert.equal(response.status,200);
 const value=await response.json();
 assert.equal(value.qa.successes,5);
 assert.deepEqual(value.public_quality,[{operation:"record",outcome:"success",latency:"1-4.99s",traffic:"consented",calls:3}]);
 assert.deepEqual(value.consented_monthly_accounts,[{month:"2026-11",accounts:1},{month:"2026-12",accounts:2}]);
 assert.doesNotMatch(JSON.stringify(value),/fixture-a|fixture-b|owner@example/);
 const central=await readFinderSources({FINDER_EARTHDATA_MAINTENANCE_SECRET:secret,FINDER_EARTHDATA_SITE_SERVICE_TOKEN:"fixture"},{fetcher:async()=>Response.json(value)});
 assert.equal(central[0].status,"verified");
 assert.equal(central[0].public_quality[0].latency,"1-4.99s");
 const purge=await handler(req("/internal/finder-retention","POST"),env);
 assert.equal(purge.status,200);
 const receipt=await purge.json();assert.equal(receipt.account_rows_deleted,1);assert.equal(receipt.preferences_deleted,1);
 assert.equal(db.prepare("SELECT COUNT(*) n FROM finder_account_day WHERE day='2026-11-16'").get().n,1);
 assert.equal(db.prepare("SELECT COUNT(*) n FROM finder_measure_preferences").get().n,1);
 db.close();
});
