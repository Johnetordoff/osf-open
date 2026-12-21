import assert from "node:assert/strict";
import {test} from "node:test";
import app, {clients} from "./bundle.mjs?all-integrations";
import {frameworkCron, frameworkGroup, checkIntegration} from "./framework.mjs";
const tools = ["osf_search","osf_fetch","osf_contributors","osf_files","osf_compare"].map(name=>({
  name, annotations:{readOnlyHint:true,destructiveHint:false}, inputSchema:{type:"object"}
}));
function reply(msg, transform = () => {}) {
  const record = {id:"4827u",kind:"project",title:"fixture",withdrawn:false};
  const obj = {jsonrpc:"2.0",id:msg.id,result:msg.method==="tools/list" ? {tools:structuredClone(tools)} :
    {isError:false,structuredContent:record,content:[{type:"text",text:JSON.stringify(record)}]}};
  transform(obj);
  return Response.json(obj);
}

test("scheduled bundle checks every route once per hour and excludes checks from adoption",async t=>{
  const history=[], writes=[], calls=[], pages=[];
  const DB={async batch(rows){writes.push(...rows);},prepare(sql){return {bind:(...params)=>({
    sql,params,run:async()=>{assert.match(sql,/INSERT INTO framework_check_history/);
      assert.match(sql,/excluded.checked_at>framework_check_history.checked_at/);
      history.push(params);}
  })}}};
  t.mock.method(globalThis,"fetch",async req=>{
    if (!(req instanceof Request)) {
      calls.push(req);
      return Response.json({data:{id:"4827u",type:"nodes",attributes:{public:true,title:"fixture"}}});
    }
    pages.push([req.url,req.method]);
    assert.equal(req.redirect,"manual");
    assert.match(req.headers.get("user-agent"),/healthcheck/);
    assert.equal(req.headers.has("authorization")||req.headers.has("cookie"),false);
    if (req.url==="https://study-ledger-research.pages.dev/mcp") return reply(await req.json());
    if (req.url==="https://osf.openscholarshipframework.org/healthz/") return new Response("OK\n");
    if (req.url==="https://osf.openscholarshipframework.org/") return new Response(
      '<form method="post" action="/oauth/start/"><input name="csrfmiddlewaretoken">Sign in with OSF UAT1 · Sign in without GitHub</form>');
    if (req.url==="https://osf-open-research.johnetordoff.chatgpt.site/example")
      return new Response("The preprint links to this registration. 18 calendar days");
    if (req.url==="https://openscholarshipframework.org/") return new Response(
      '<p id="checks-score">osf-open-research.johnetordoff.chatgpt.site/checks</p>');
    throw Error("Unexpected route");
  });
  for(const minute of [4,9,14,20]){
    const promises=[];
    const scheduledTime=Date.UTC(2026,11,19,3,minute);
    const group = frameworkGroup(clients,minute);
    assert.ok(group.length<=5);
    await app.scheduled({cron:frameworkCron,scheduledTime},{DB},{waitUntil:p=>promises.push(p)});
    await Promise.all(promises);
    const rows=history.filter(row=>row[2]===new Date(scheduledTime).toISOString());
    assert.deepEqual(rows.map(row=>row[0]).sort(),group.sort());
    for(const row of rows) assert.deepEqual(row.slice(4),[200,"pass"],row[0]);
  }
  assert.equal(history.length,19);
  assert.equal(new Set(history.map(row=>row[0])).size,history.length);
  assert.equal(pages.filter(([,method])=>method==="POST").length,2);
  assert.equal(calls.length,14);
  assert.ok(calls.every(url=>new URL(url).pathname==="/v2/nodes/4827u/"));
  assert.ok(!writes.some(row=>row.sql.includes("DELETE ")));
  const events=writes.filter(row=>row.sql.includes("INSERT INTO daily("));
  assert.deepEqual(events.map(row=>row.params[2]).sort(),clients.filter(c=>c!=="registry").sort());
  for(const row of events) assert.deepEqual(row.params.slice(3),["tool_call",0,0,1,0]);
  assert.doesNotMatch(JSON.stringify({writes,history}),/fixture|4827u|csrfmiddlewaretoken/);
});

test("HTTP 200 cannot hide a broken discovery contract or a wrong record",async()=>{
  for (const [phase,reason,mutate] of [
    ["discovery","schema",o=>o.result.tools.pop()],
    ["discovery","schema",o=>o.result.tools[0].annotations.readOnlyHint=false],
    ["record","protocol",o=>o.id="wrong"],
    ["record","protocol",o=>o.error={code:-32602}],
    ["record","content",o=>o.result.isError=true],
    ["record","content",o=>o.result.structuredContent.id="other"],
    ["record","content",o=>o.result.content[0].text="unexpected"],
  ]) {
    const handler=async req=>reply(await req.json(),obj=>{if(obj.id==="framework-"+phase)mutate(obj);});
    assert.deepEqual(await checkIntegration("codex",handler,{}),{name:"codex",phase,status:200,reason});
  }
  assert.equal((await checkIntegration("codex",async req=>reply(await req.json()),{})).reason,"pass");
});

test("Projects rejects redirects, outage pages and oversized or missing content and can recover",async()=>{
  for (const [reason,respond] of [
    ["http",()=>new Response(null,{status:302})],
    ["http",()=>new Response("OK",{status:503})],
    ["content",()=>new Response("<html>Unavailable</html>")],
    ["content",()=>new Response("OK"+" ".repeat(256*1024))],
    ["network",()=>{throw Error("private");}],
    ["pass",()=>new Response("OK")],
  ]) {
    const outcome=await checkIntegration("projects-readiness",null,{},respond);
    assert.equal(outcome.reason,reason);
    assert.doesNotMatch(JSON.stringify(outcome),/private/);
  }
  const partial=await checkIntegration("projects-sign-in",null,{},()=>new Response('Sign in with OSF UAT1'));
  assert.equal(partial.reason,"content");
});

test("a throttled Projects sign-in page stops after one GET and requires the full form next time", async () => {
  const form = '<form method="post" action="/oauth/start/"><input name="csrfmiddlewaretoken">Sign in with OSF UAT1 · Sign in without GitHub</form>';
  let calls = 0;
  const send = async request => {
    assert.equal(request.method, "GET");
    assert.match(request.headers.get("user-agent"), /healthcheck/);
    return ++calls === 1 ? new Response(form, {status:429, headers:{"Retry-After":"60"}}) : new Response(form);
  };
  const run = () => checkIntegration("projects-sign-in", null, {}, send);
  assert.deepEqual(await run(), {name:"projects-sign-in", phase:"page", status:429, reason:"http"});
  assert.equal(calls, 1);
  assert.equal((await run()).reason, "pass");
  assert.equal(calls, 2);
});

test("the rollout detects a tool throttle under HTTP 200 and returns only its safe delay",async()=>{
  let reads=0;
  const report=await checkIntegration("codex",async req=>{
    reads++;
    const msg=await req.json();
    return reply(msg,o=>{if(msg.method==="tools/call")o.result={
      isError:true,_meta:{rateLimited:true,retryAfterSeconds:3600,detail:"private"}
    };});
  },{});
  assert.equal(reads,2);
  assert.deepEqual(report,{name:"codex",phase:"record",status:200,reason:"content",throttled:true,retryAfterSeconds:3600});
});

// Captured slot 97 signature: the fixed public example page itself returned 503.
test("native example 503 never passes on matching text or retries; later eligible exact page recovers", async () => {
  const expected = "The preprint links to this registration. 18 calendar days";
  let calls = 0;
  const run = (status, body) => checkIntegration("osf-open-example", null, {}, async request => {
    calls++;
    assert.equal(request.url, "https://osf-open-research.johnetordoff.chatgpt.site/example");
    assert.equal(request.method, "GET");
    assert.equal(request.redirect, "manual");
    assert.match(request.headers.get("user-agent"), /healthcheck/);
    assert.equal(request.headers.has("cookie") || request.headers.has("authorization"), false);
    return new Response(body, {status, headers:{"Retry-After":"3600"}});
  });
  assert.deepEqual(await run(503, expected), {name:"osf-open-example",phase:"page",status:503,reason:"http"});
  assert.equal(calls, 1);
  // Separate simulated eligible windows, not a runtime retry.
  assert.deepEqual(await run(200, "Unavailable"), {name:"osf-open-example",phase:"page",status:200,reason:"content"});
  assert.equal(calls, 2);
  assert.deepEqual(await run(200, expected), {name:"osf-open-example",phase:"page",status:200,reason:"pass"});
  assert.equal(calls, 3);
});
