import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeHandler} from './collector.mjs';
let writes=[],qualityWrites=[],feedbackWrites=[],errorWrites=[];
const env={READ_TOKEN:'read',INGEST_TOKEN:'write',QA_TOKEN:'qa',INSTALL_SALT:'salt',DB:{prepare(sql){return {bind(...params){return {sql,params,all:async()=>({results:[]}),run:async()=>{if(sql.includes('feedback_vote'))feedbackWrites.push({sql,params});if(sql.includes('quality_daily'))qualityWrites.push({sql,params});return {}}}}}},async batch(v){writes.push(...v.filter(x=>!x.sql.includes('quality_daily')&&!x.sql.includes('error_daily')&&!x.sql.includes('failure_hourly')));qualityWrites.push(...v.filter(x=>x.sql.includes('quality_daily')));errorWrites.push(...v.filter(x=>x.sql.includes('error_daily')))}}};
const mock=async(_,options)=>Response.json({jsonrpc:'2.0',id:JSON.parse(options.body).id,result:{isError:false,content:[]}});
const app=makeHandler(mock);const base='https://example.com';
const rpc=(method,path='/mcp/claude',headers={})=>new Request(base+path,{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params:{name:'osf_search',arguments:{kind:'project',query:'never stored'}}})});
async function hit(req){const p=[];const r=await app.fetch(req,env,{waitUntil:x=>p.push(x)});await Promise.all(p);return r;}
test('authenticated stats only',async()=>{assert.equal((await hit(new Request(base+'/stats'))).status,401);assert.equal((await hit(new Request(base+'/stats',{headers:{authorization:'Bearer read'}}))).status,200)});
test('protocol discovery is not adoption',async()=>{writes=[];assert.equal((await hit(rpc('tools/list'))).status,200);assert.equal(writes.length,0)});
test('successful call counts no prompt or IDs',async()=>{writes=[];assert.equal((await hit(rpc('tools/call'))).status,200);assert.equal(writes.length,1);assert.deepEqual(writes[0].params.slice(1),['openscholarshipframework.org','claude','tool_call',1,1,0,0]);assert.ok(!JSON.stringify(writes).includes('never stored'))});
test('known QA isolated',async()=>{writes=[];await hit(rpc('tools/call','/mcp/claude',{authorization:'Bearer qa'}));assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0])});
test('unknown platform denied',async()=>assert.equal((await hit(rpc('tools/call','/mcp/other'))).status,404));
test('untrusted public recording denied',async()=>assert.equal((await hit(new Request(base+'/record',{method:'POST',body:'{}'}))).status,401));
test('explicit opt-in only, fingerprint is never stored',async()=>{writes=[];const id='a'.repeat(32);await hit(rpc('tools/call','/mcp/deepseek',{'x-analytics-opt-in':'1','x-analytics-installation':id}));assert.equal(writes.length,2);assert.match(writes[1].params[3],/^[a-f0-9]{64}$/);assert.ok(!JSON.stringify(writes).includes(id));});
test('known crawlers are excluded',async()=>{writes=[];await hit(rpc('tools/call','/mcp/claude',{'user-agent':'Googlebot'}));assert.deepEqual(writes[0].params.slice(-4),[0,0,0,1])});
test('upstream failure does not report a success',async()=>{writes=[];const failing=makeHandler(async()=>Response.json({jsonrpc:'2.0',id:1,result:{isError:true}}));const p=[];await failing.fetch(rpc('tools/call'),env,{waitUntil:x=>p.push(x)});await Promise.all(p);assert.deepEqual(writes[0].params.slice(-4),[1,0,0,0]);});

test('installation pseudonyms deduplicate within a platform, not across platforms, and require consent',async()=>{const a='a'.repeat(32),b='b'.repeat(32);const opts=id=>({'x-analytics-opt-in':'1','x-analytics-installation':id});const h=async(path,headers)=>{writes=[];await hit(rpc('tools/call',path,headers));return writes.length===2?writes[1].params[3]:null};const first=await h('/mcp/claude',opts(a));assert.ok(first);assert.equal(await h('/mcp/claude',opts(a)),first);assert.notEqual(await h('/mcp/claude',opts(b)),first);assert.notEqual(await h('/mcp/codex',opts(a)),first);assert.equal(await h('/mcp/claude',{'x-analytics-installation':a}),null);assert.equal(await h('/mcp/claude',{...opts(a),authorization:'Bearer qa'}),null);assert.equal(await h('/mcp/claude',{...opts(a),'user-agent':'Googlebot'}),null)});

// Account linkage: authorization for measurement only, never a research credential.
async function signed(client,subject,mode="n",expires=Math.floor(Date.now()/1000)+3600){const key=await crypto.subtle.importKey("raw",new TextEncoder().encode("account-secret"),{name:"HMAC",hash:"SHA-256"},false,["sign"]);const h=async x=>Array.from(new Uint8Array(await crypto.subtle.sign("HMAC",key,new TextEncoder().encode(x))),v=>v.toString(16).padStart(2,"0")).join("");const sub=await h("account-v1|"+client+"|"+subject);const payload=["v1",client,expires,sub,mode].join(".");return payload+"."+await h("link|"+payload);}
env.ACCOUNT_KEY="account-secret";
test("valid linked account token, same account digest on repeat",async()=>{writes=[];const token=await signed("codex","synthetic-account");await hit(rpc("tools/call","/mcp/codex",{"x-osf-account-measurement":token}));await hit(rpc("tools/call","/mcp/codex",{"x-osf-account-measurement":await signed("codex","synthetic-account")}));const a=writes.filter(x=>x.sql.includes("INSERT INTO account_daily"));assert.equal(a.length,2);assert.equal(a[0].params[3],a[1].params[3]);assert.deepEqual(a[0].params.slice(4,6),["linked","normal"]);assert.ok(!JSON.stringify(writes).includes("synthetic-account"));});
test("expired, wrong-platform, malformed and tampered account keys cannot count accounts",async()=>{const valid=await signed("codex","synthetic-account");for(const t of [valid+"x",await signed("claude","synthetic-account"),await signed("codex","synthetic-account","n",Math.floor(Date.now()/1000)-60),"invalid"]){writes=[];await hit(rpc("tools/call","/mcp/codex",{"x-osf-account-measurement":t}));assert.equal(writes.length,1);}});
test("QA link token isolates QA accounts without increasing normal usage",async()=>{writes=[];await hit(rpc("tools/call","/mcp/codex",{"x-osf-account-measurement":await signed("codex","test","q")}));assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);assert.deepEqual(writes[1].params.slice(4,6),["linked","qa"]);});
test("native account hashes only accepted via authenticated ingestion for designated Site labels",async()=>{writes=[];const p={domain:"openscholarshipframework.org",client:"chatgpt-live",kind:"tool_call",success:true,accountDigest:"c".repeat(64)};const send=x=>hit(new Request(base+"/record",{method:"POST",headers:{authorization:"Bearer write"},body:JSON.stringify(x)}));assert.equal((await send(p)).status,202);assert.deepEqual(writes[1].params.slice(4,6),["native","normal"]);writes=[];await send({...p,qa:true});assert.equal(writes.length,1);writes=[];await send({...p,client:"claude"});assert.equal(writes.length,1);});

test('quality operation, technical outcome and duration only; QA isolated',async()=>{qualityWrites=[];await hit(rpc('tools/call','/mcp/claude',{authorization:'Bearer qa'}));assert.equal(qualityWrites.length,1);const p=qualityWrites[0].params;assert.equal(p[3],'osf_search');assert.equal(p[4],'success');assert.ok(['lt250ms','250-999ms','1-4.99s','5s_plus'].includes(p[5]));assert.equal(p[6],'qa');assert.ok(!JSON.stringify(qualityWrites).includes('never stored'));});
test('unknown operation is bucketed, not stored verbatim',async()=>{qualityWrites=[];const r=new Request(base+'/mcp/codex',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'private-arbitrary-input'}})});await hit(r);assert.equal(qualityWrites[0].params[3],'other');assert.ok(!JSON.stringify(qualityWrites).includes('private-arbitrary-input'));});
test('feedback verifies ingestion authorization and fixed dimensions',async()=>{feedbackWrites=[];const vote={client:'codex',digest:'f'.repeat(64),purpose:'find_research',rating:'helpful',issue:'none',qa:true};const req=(x,token)=>new Request(base+'/feedback',{method:'POST',headers:token?{authorization:'Bearer '+token}:{},body:JSON.stringify(x)});assert.equal((await hit(req(vote,null))).status,401);assert.equal((await hit(req({...vote,purpose:'arbitrary text'},'write'))).status,400);assert.equal((await hit(req(vote,'write'))).status,202);assert.equal(feedbackWrites.length,1);assert.equal(feedbackWrites[0].params.at(-1),'qa');});

// Integrate the actual upstream dispatcher, not a success stub. Invalid requests do not need OSF access.
import ledger from "../study-ledger/chatgpt/worker.mjs";
const registryBody=(args,id=1)=>new Request(base+"/mcp/registry",{method:"POST",headers:{"content-type":"application/json",authorization:"Bearer qa","mcp-protocol-version":"2025-11-25"},body:JSON.stringify({jsonrpc:"2.0",id,method:"tools/call",params:{name:"osf_search",arguments:args}})});
async function runGateway(app,request){const pending=[];const res=await app.fetch(request,env,{waitUntil:x=>pending.push(x)});await Promise.all(pending);return res;}
const realGateway=makeHandler((url,options)=>ledger.fetch(new Request(url,options),{}));
for(const [label,args,reason] of [["missing kind",{query:"never stored"},"missing_kind"],["string limit",{kind:"project",query:"never stored",limit:"1"},"invalid_limit"]]){
 test("registry real upstream regression: "+label,async()=>{writes=[];qualityWrites=[];errorWrites=[];const res=await runGateway(realGateway,registryBody(args));const obj=await res.json();assert.equal(res.status,200);assert.equal(obj.error.code,-32602);assert.equal(obj.error.data.reason,reason);assert.deepEqual(errorWrites[0].params.slice(3),["osf_search","qa",reason,-32602,200]);assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);assert.ok(!JSON.stringify(errorWrites).includes("never stored"));});
}
test("registry valid request uses real dispatcher and preserves request protocol version",async t=>{writes=[];qualityWrites=[];errorWrites=[];t.mock.method(globalThis,"fetch",async()=>Response.json({data:[],links:{next:null},meta:{total:0}}));const g=makeHandler((url,options)=>{assert.equal(options.headers["mcp-protocol-version"],"2025-11-25");return ledger.fetch(new Request(url,options),{});});const res=await runGateway(g,registryBody({kind:"project",query:"never stored",limit:1}));const r=await res.json();assert.equal(r.result.isError,false);assert.equal(errorWrites.length,0);assert.equal(qualityWrites[0].params[4],"success");});
for(const [label,upstream,reason,code,status] of [
 ["non-JSON",async()=>new Response("private response"),"invalid_json",0,200],
 ["missing result",async()=>Response.json({jsonrpc:"2.0",id:1}),"missing_result",0,200],
 ["wrong ID",async()=>Response.json({jsonrpc:"2.0",id:2,result:{}}),"response_id_mismatch",0,200],
 ["arbitrary RPC code",async()=>Response.json({jsonrpc:"2.0",id:1,error:{code:998877,message:"private response"}}),"unrecognized_rpc_code",0,200],
 ["rate limit",async()=>new Response("private response",{status:429}),"http_rate_limit",0,429],
 ["network",async()=>{throw Error("private response")},"upstream_network",0,0]
])test("registry diagnostic: "+label,async()=>{writes=[];errorWrites=[];await runGateway(makeHandler(upstream),registryBody({kind:"project",query:"never stored"}));assert.deepEqual(errorWrites[0].params.slice(3),["osf_search","qa",reason,code,status]);assert.ok(!JSON.stringify(errorWrites).includes("private response"));assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);});

test("trusted native ChatGPT Live diagnostic accepts fixed reasons only and excludes owner QA",async()=>{
 const payload={domain:"openscholarshipframework.org",client:"chatgpt-live",kind:"tool_call",success:false,qa:true,quality:{operation:"osf_fetch",outcome:"tool_error",latency:"lt250ms"},diagnostic:{reason:"invalid_identifier",code:0,status:200}};
 const send=x=>hit(new Request(base+"/record",{method:"POST",headers:{authorization:"Bearer write"},body:JSON.stringify(x)}));
 errorWrites=[];writes=[];assert.equal((await send(payload)).status,202);assert.deepEqual(errorWrites[0].params.slice(3),["osf_fetch","qa","invalid_identifier",0,200]);assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);
 for(const x of [{...payload,diagnostic:{reason:"arbitrary user text",code:0,status:200}},{...payload,diagnostic:{...payload.diagnostic,raw:"private"}},{...payload,success:true},{...payload,client:"codex"}]){
  errorWrites=[];await send(x);assert.equal(errorWrites.length,0);
 }
});
test("untrusted native diagnostic cannot write anything",async()=>{
 errorWrites=[];const r=await hit(new Request(base+"/record",{method:"POST",body:JSON.stringify({diagnostic:{reason:"invalid_identifier",code:0,status:200}})}));assert.equal(r.status,401);assert.equal(errorWrites.length,0);
});

test("one authenticated page view counts exactly once and does not become a tool call",async()=>{
 writes=[];errorWrites=[];const r=await hit(new Request(base+"/record",{method:"POST",headers:{authorization:"Bearer write"},body:JSON.stringify({domain:"openscholarshipframework.org",client:"website",kind:"page_view",success:true})}));
 assert.equal(r.status,202);assert.equal(writes.length,1);assert.deepEqual(writes[0].params.slice(2),["website","page_view",1,1,0,0]);assert.equal(errorWrites.length,0);
});
for(const [label,method,headers,body,status,reason,code] of [
 ["method","GET",{},null,405,"method_not_allowed",0],
 ["origin","POST",{origin:"https://invalid.example","content-type":"application/json"},"{}",403,"origin_not_allowed",0],
 ["media type","POST",{},"anything",415,"unsupported_media_type",0],
 ["invalid JSON","POST",{"content-type":"application/json"},"{private",400,"invalid_json",-32700],
 ["oversized","POST",{"content-type":"application/json","content-length":"65537"},"{}",413,"oversized_message",0],
 ["non-object","POST",{"content-type":"application/json"},"[]",400,"invalid_message",-32600]
])test("early gateway failure: "+label,async()=>{
 writes=[];errorWrites=[];qualityWrites=[];const r=new Request(base+"/mcp/registry",{method,headers:{...headers,authorization:"Bearer qa"},body});
 assert.equal((await hit(r)).status,status);assert.equal(writes.length,1);assert.deepEqual(writes[0].params.slice(2),["registry","protocol_request",0,0,1,0]);
 assert.deepEqual(errorWrites[0].params.slice(3),["other","qa",reason,code,status]);assert.equal(qualityWrites.length,0);assert.ok(!JSON.stringify(errorWrites).includes("private"));
});
test("normal registry unknown tool is counted and diagnosed without storing arbitrary identifier",async()=>{
 writes=[];errorWrites=[];const r=new Request(base+"/mcp/registry",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"unknown-private-tool",arguments:{}}})});
 const res=await runGateway(realGateway,r);assert.equal((await res.json()).error.data.reason,"unknown_tool");assert.deepEqual(writes[0].params.slice(-4),[1,0,0,0]);assert.deepEqual(errorWrites[0].params.slice(3),["other","normal","unknown_tool",-32602,200]);assert.ok(!JSON.stringify(errorWrites).includes("unknown-private-tool"));
});
test("unrecognized RPC method is separate from tool adoption",async()=>{
 writes=[];errorWrites=[];const r=await runGateway(realGateway,rpc("private-method","/mcp/registry"));
 assert.equal((await r.json()).error.code,-32601);assert.deepEqual(writes[0].params.slice(2),["registry","protocol_request",1,0,0,0]);assert.deepEqual(errorWrites[0].params.slice(3),["other","normal","unknown_method",-32601,200]);
});
test("reserved server code is retained; arbitrary numeric code remains bounded",async()=>{
 for(const [code,reason,expected] of [[-32098,"rpc_server_error",-32098],[123456789,"unrecognized_rpc_code",0]]){
   errorWrites=[];await runGateway(makeHandler(async()=>Response.json({jsonrpc:"2.0",id:1,error:{code,message:"private"}})),registryBody({kind:"project",query:"fixture"}));assert.deepEqual(errorWrites[0].params.slice(3),["osf_search","qa",reason,expected,200]);
 }
});

test("native protocol rejection ingestion preserves only bounded reason/code/status",async()=>{
 const payload={domain:"openscholarshipframework.org",client:"chatgpt-live",kind:"protocol_request",success:false,qa:true,quality:{operation:"other",outcome:"protocol_error",latency:"lt250ms"}};
 for(const diagnostic of [{reason:"invalid_json",code:-32700,status:400},{reason:"unknown_method",code:-32601,status:200},{reason:"invalid_params",code:-32602,status:200}]){
  writes=[];errorWrites=[];qualityWrites=[];
  const res=await hit(new Request(base+"/record",{method:"POST",headers:{authorization:"Bearer write"},body:JSON.stringify({...payload,diagnostic})}));assert.equal(res.status,202);assert.deepEqual(errorWrites[0].params.slice(3),["other","qa",diagnostic.reason,diagnostic.code,diagnostic.status]);assert.equal(qualityWrites.length,0);assert.deepEqual(writes[0].params.slice(2),["chatgpt-live","protocol_request",0,0,1,0]);
 }
});

// A dispatched request still consumes one attempt if the gateway gets no usable reply.
// A valid linked account and opt-in installation must receive no adoption credit.
for (const [label, upstream, http, outcome, reason, upstreamStatus] of [
  ["connection error", () => { throw new TypeError("private response"); }, 503, "unavailable", "upstream_network", 0],
  ["timeout", () => { throw new DOMException("private response", "TimeoutError"); }, 503, "unavailable", "upstream_network", 0],
  ["non-JSON", () => new Response("private response"), 200, "protocol_error", "invalid_json", 200],
]) {
  for (const [traffic, headers, counts] of [
    ["normal", {}, [1, 0, 0, 0]],
    ["qa", {authorization: "Bearer qa"}, [0, 0, 1, 0]],
    ["crawler", {"user-agent": "Googlebot"}, [0, 0, 0, 1]],
  ]) {
    test(`failed attempt accounting: ${label}, ${traffic}`, async () => {
      writes = []; qualityWrites = []; errorWrites = [];
      const calls = [];
      const gateway = makeHandler(async (url, options) => {
        calls.push({url, options});
        return upstream();
      });
      const request = rpc("tools/call", "/mcp/claude", {
        ...headers, "x-analytics-opt-in": "1", "x-analytics-installation": "b".repeat(32),
        "x-osf-account-measurement": await signed("claude", "synthetic-account"),
      });
      const message = await request.clone().json();
      const response = await runGateway(gateway, request);
      assert.equal(calls.length, 1);
      const {url, options} = calls[0];
      assert.equal(url, "https://study-ledger-research.pages.dev/mcp");
      assert.equal(options.method, "POST");
      assert.deepEqual(JSON.parse(options.body), message);
      for (const key of ["authorization", "x-osf-account-measurement", "x-analytics-installation"]) {
        assert.equal(new Headers(options.headers).has(key), false);
      }
      assert.equal(response.status, http);
      if (http === 503) assert.deepEqual(await response.json(), {error: "Study Ledger upstream unavailable"});
      else assert.equal(await response.text(), "private response");

      assert.equal(writes.length, 1, "only one daily row, no installation or account credit");
      assert.match(writes[0].sql, /INSERT INTO daily\(/);
      assert.deepEqual(writes[0].params.slice(2), ["claude", "tool_call", ...counts]);
      assert.equal(qualityWrites.length, 1);
      assert.deepEqual(qualityWrites[0].params.slice(3, 5), ["osf_search", outcome]);
      assert.equal(qualityWrites[0].params[6], traffic);
      assert.equal(errorWrites.length, 1);
      assert.deepEqual(errorWrites[0].params.slice(3), ["osf_search", traffic, reason, 0, upstreamStatus]);
      assert.doesNotMatch(JSON.stringify([writes, qualityWrites, errorWrites]), /private response|never stored|synthetic-account/);
    });
  }
}

const toolReply = {jsonrpc: "2.0", id: 1, result: {content: [{type: "text", text: "private response"}]}};
const streamHeaders = {"content-type":"text/event-stream; charset=utf-8","mcp-session-id":"local-fixture"};
const event = obj => "data: " + JSON.stringify(obj) + "\r\n\r\n";
function resetRecords() {
  writes = []; qualityWrites = []; errorWrites = [];
}
function verifyAttempt(success, reason) {
  assert.equal(writes.length, 1);
  assert.deepEqual(writes[0].params.slice(3), ["tool_call", 1, Number(success), 0, 0]);
  assert.equal(qualityWrites.length, 1);
  assert.deepEqual(errorWrites.map(x => x.params[5]), reason ? [reason] : []);
  assert.doesNotMatch(JSON.stringify([writes,qualityWrites,errorWrites]), /private response|never stored/);
}

test("malformed tool replies never earn adoption credit", async () => {
  for (const result of [{}, {content:"invalid"}, {content:[{}]}, {content:[{type:"text"}]},
                        {content:[],isError:"false"}, {content:[],structuredContent:42}]) {
    resetRecords();
    const payload = {...toolReply, result};
    const reply = await runGateway(makeHandler(() => Response.json(payload)), rpc("tools/call", "/mcp/claude", {
      "x-analytics-opt-in":"1","x-analytics-installation":"a".repeat(32),
      "x-osf-account-measurement":await signed("claude","synthetic-account"),
    }));
    assert.deepEqual(await reply.json(), payload);
    verifyAttempt(false,"invalid_tool_result");
  }
});

test("stream returns before EOF, counts one matching result and passes every byte through", {timeout:4000}, async t => {
  resetRecords();
  const pending = [];
  let source;
  const body = new ReadableStream({start(c) { source = c; }});
  let closed = false;
  t.after(() => { if (!closed) source.close(); });
  const app = makeHandler(() => new Response(body, {headers:streamHeaders}));
  const reply = await app.fetch(rpc("tools/call"),env,{waitUntil:x=>pending.push(x)});
  assert.equal(reply.headers.get("mcp-session-id"),"local-fixture");
  assert.match(reply.headers.get("content-type"), /^text\/event-stream/);
  const readBack = reply.text();
  const before = ": heartbeat\r\n\r\n" + event({jsonrpc:"2.0",method:"notifications/progress"})
      + event({...toolReply,id:2}) + event({...toolReply,id:1,method:"ping"});
  const message = 'event: message\r\ndata: {"jsonrpc":"2.0",\r\ndata: "id":1,"result":{"content":[{"type":"text","text":"☃"}]}}\r\n\r\n';
  const send = s => source.enqueue(new TextEncoder().encode(s));
  send(before);
  // Split a multibyte character and the CRLF delimiters at byte boundaries.
  for (const byte of new TextEncoder().encode(message)) source.enqueue(Uint8Array.of(byte));
  await Promise.all(pending);
  verifyAttempt(true);
  const after = event(toolReply);
  send(after);
  source.close(); closed = true;
  assert.equal(await readBack, before + message + after);
  verifyAttempt(true);
});

test("stream errors, mismatched IDs and incomplete events earn no success", async () => {
  for (const [data,reason] of [
    [event({...toolReply,result:{...toolReply.result,isError:true}}),"tool_error"],
    [event({...toolReply,id:2}),"response_id_mismatch"],
    ["data: private response\n\n","invalid_json"],
    [event(toolReply).trim(),"missing_result"],
  ]) {
    resetRecords();
    const reply = await runGateway(makeHandler(() => new Response(data,{headers:streamHeaders})),rpc("tools/call"));
    assert.equal(await reply.text(), data);
    verifyAttempt(false,reason);
  }
});

test("bounded JSON and SSE inspection preserves large upstream bodies", async () => {
  const large = JSON.stringify({...toolReply,result:{content:[{type:"text", text:"x".repeat(1024*1024)}]}});
  for (const [type,prefix] of [["application/json",""],["text/event-stream","data: "]]) {
    resetRecords();
    const text = prefix + large + "\n\n";
    const reply = await runGateway(makeHandler(() => new Response(text,{headers:{"content-type":type}})),rpc("tools/call"));
    assert.equal((await reply.text()) === text,true);
    verifyAttempt(false,"inspection_limit");
  }
});

test("long-lived discovery streams are forwarded without adoption counts", {timeout:4000}, async t => {
  resetRecords();
  const pending = [];
  let source;
  const body = new ReadableStream({start(c) { source=c; }});
  t.after(() => source.close());
  const app = makeHandler(() => new Response(body,{headers:streamHeaders}));
  const reply = await app.fetch(rpc("tools/list"), env, {waitUntil:x=>pending.push(x)});
  source.enqueue(new TextEncoder().encode(event({...toolReply,result:{tools:[]}})));
  await Promise.all(pending);
  assert.equal(writes.length,0);
  assert.equal(errorWrites.length,0);
  const reader = reply.body.getReader();
  assert.equal((await reader.read()).done,false);
  reader.releaseLock();
});

test("inspection deadline releases a stalled observer without cancelling delivery", {timeout:4000}, async t => {
  const original = globalThis.setTimeout;
  t.mock.method(globalThis,"setTimeout",(fn,ms,...args) => original(fn,ms===5000 ? 10 : ms,...args));
  for (const [type,data] of [["application/json",JSON.stringify(toolReply)],["text/event-stream",event(toolReply)]]) {
    resetRecords();
    let source;
    const body = new ReadableStream({start(c) { source = c; }});
    const app = makeHandler(() => new Response(body,{headers:{"content-type":type}}));
    const reply = await runGateway(app,rpc("tools/call"));
    verifyAttempt(false,"inspection_timeout");
    source.enqueue(new TextEncoder().encode(data));
    source.close();
    assert.equal(await reply.text(), data);
    verifyAttempt(false,"inspection_timeout");
  }
});

test("registry dispatcher network failure is excluded QA and a later corrected request can recover",async t=>{
  let calls=0, failed=true;
  t.mock.method(globalThis,"fetch",async()=>{
    calls++;
    if(failed)throw new TypeError("synthetic upstream network detail");
    return Response.json({data:[],links:{next:null},meta:{total:0}});
  });
  const gateway=makeHandler((url,options)=>ledger.fetch(new Request(url,options),{}));
  writes=[];qualityWrites=[];errorWrites=[];
  const args={kind:"project",query:"synthetic public topic",limit:1};
  let response=await runGateway(gateway,registryBody(args));
  let body=await response.json();
  assert.equal(response.status,200);
  assert.equal(body.result.isError,true);
  assert.deepEqual(errorWrites[0].params.slice(3),["osf_search","qa","upstream_network",0,200]);
  assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);
  assert.equal(qualityWrites[0].params[4],"tool_error");
  assert.equal(calls,1);
  assert.ok(!JSON.stringify([body,errorWrites,writes,qualityWrites]).includes("synthetic upstream network detail"));
  assert.ok(!JSON.stringify([errorWrites,writes,qualityWrites]).includes("synthetic public topic"));
  // Simulate a separate later eligible request, not a retry loop.
  failed=false;writes=[];qualityWrites=[];errorWrites=[];
  response=await runGateway(gateway,registryBody(args));
  body=await response.json();
  assert.equal(response.status,200);
  assert.equal(body.result.isError,false);
  assert.equal(errorWrites.length,0);
  assert.equal(qualityWrites[0].params[4],"success");
  assert.deepEqual(writes[0].params.slice(-4),[0,0,1,0]);
  assert.equal(calls,2);
});

import {checkIntegration} from './framework.mjs';
test("scheduled gateway fetch content failures remain QA failures and later exact fixture recovers",async t=>{
  let calls=0, mode="network";
  t.mock.method(globalThis,"fetch",async()=>{
    calls++;
    if(mode==="network")throw new TypeError("synthetic private upstream detail");
    if(mode==="http")return new Response("synthetic private upstream detail",{status:503});
    return Response.json({data:{id:"4827u",type:"nodes",attributes:{public:true,title:"Synthetic public project"}}});
  });
  const gateway=makeHandler((url,options)=>ledger.fetch(new Request(url,options),{}));
  for(const kind of ["network","http","recovered"]){
    mode=kind;writes=[];qualityWrites=[];errorWrites=[];
    const before=calls;
    const result=await checkIntegration("chatgpt",gateway.fetch.bind(gateway),env);
    assert.equal(calls,before+1);
    assert.deepEqual(result,{name:"chatgpt",phase:"record",status:200,
      ...(kind==="recovered"?{reason:"pass"}:{reason:"content",unavailable:true})});
    assert.deepEqual(writes[0].params.slice(-4),[0,0,0,1]);
    assert.equal(qualityWrites[0].params[4],kind==="recovered"?"success":"tool_error");
    if(kind==="recovered")assert.equal(errorWrites.length,0);
    else assert.deepEqual(errorWrites[0].params.slice(3),["osf_fetch","crawler",kind==="http"?"upstream_503":"upstream_"+kind,0,200]);
    assert.ok(!JSON.stringify([errorWrites,writes,qualityWrites]).includes("synthetic private upstream detail"));
    assert.ok(!JSON.stringify([errorWrites,writes,qualityWrites]).includes("4827u"));
  }
});


// Hosted Finder routes: allowlisted upstreams only, recorded under the Finder's own domain.
import {finderRoutes} from "./finder-routes.mjs";
const finderCall=(path,headers={},params={name:"arxiv_search",arguments:{query:"x"}})=>new Request(base+path,{method:"POST",headers:{"content-type":"application/json",...headers},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params})});
test("finder route forwards to its listed Site and records that domain and platform",async()=>{
  writes=[];const seen=[];const app=makeHandler(async(url,options)=>{seen.push({url,options});return Response.json({jsonrpc:"2.0",id:1,result:{isError:false,content:[]}});});
  const p=[];const res=await app.fetch(finderCall("/finder/finder-for-arxiv/mcp/claude-code",{"x-analytics-opt-in":"1","x-analytics-installation":"a".repeat(32)}),env,{waitUntil:x=>p.push(x)});await Promise.all(p);
  assert.equal(res.status,200);assert.equal(seen.length,1);assert.equal(seen[0].url,finderRoutes["finder-for-arxiv"]);
  assert.equal(seen[0].options.redirect,"error");
  for(const k of ["x-analytics-opt-in","x-analytics-installation","authorization","x-osf-account-measurement"])assert.equal(Object.hasOwn(seen[0].options.headers,k),false);
  assert.deepEqual(writes[0].params.slice(1,4),[new URL(finderRoutes["finder-for-arxiv"]).hostname,"claude-code","tool_call"]);
});
test("every R1 campus route reaches only its own campus endpoint",async()=>{
  const seen=[];const app=makeHandler(async url=>{seen.push(url);return Response.json({jsonrpc:"2.0",id:1,result:{isError:false,content:[]}});});
  const p=[];await app.fetch(finderCall("/finder/r1-affiliation-mit/mcp/claude-code"),env,{waitUntil:x=>p.push(x)});await Promise.all(p);
  assert.deepEqual(seen,[finderRoutes["r1-affiliation-mit"]]);assert.match(seen[0],/^https:\/\/r1-research-finder\.johnetordoff\.chatgpt\.site\/campus\/\d{3}\/mcp$/);
});
test("unknown Finder, unknown platform and crafted paths are refused without an upstream call",async()=>{
  writes=[];let calls=0;const app=makeHandler(async()=>{calls++;return Response.json({});});
  for(const path of ["/finder/finder-for-nowhere/mcp/claude-code","/finder/finder-for-arxiv/mcp/other","/finder/finder-for-arxiv/mcp/","/finder/finder-for-arxiv/../mcp/claude","/finder/__proto__/mcp/claude-code","/finder/constructor/mcp/claude-code","/finder/finder-for-arxiv/mcp/claude-code/extra"]){
    const p=[];const res=await app.fetch(finderCall(path),env,{waitUntil:x=>p.push(x)});await Promise.all(p);assert.equal(res.status,404,path);
  }
  assert.equal(calls,0);assert.equal(writes.length,0);
});
test("finder upstream failure is a Finder failure, not a Study Ledger success",async()=>{
  writes=[];errorWrites=[];const app=makeHandler(async()=>{throw Error("down");});
  const p=[];const res=await app.fetch(finderCall("/finder/finder-for-biorxiv/mcp/claude-code"),env,{waitUntil:x=>p.push(x)});await Promise.all(p);
  assert.equal(res.status,503);assert.equal((await res.json()).error,"Finder upstream unavailable");
  assert.deepEqual(writes[0].params.slice(1,6),[new URL(finderRoutes["finder-for-biorxiv"]).hostname,"claude-code","tool_call",1,0]);
});
test("finder invalid params pass through without Study Ledger search hints",async()=>{
  const reply={jsonrpc:"2.0",id:1,error:{code:-32602,message:"Finder says query is required"}};
  const app=makeHandler(async()=>Response.json(reply));
  const p=[];const res=await app.fetch(finderCall("/finder/finder-for-arxiv/mcp/claude-code",{},{name:"arxiv_search",arguments:{}}),env,{waitUntil:x=>p.push(x)});await Promise.all(p);
  assert.deepEqual(await res.json(),reply);
});
test("Finder domains are recordable and the Study Ledger route is unchanged",async()=>{
  const {domains}=await import("./collector.mjs");
  for(const url of Object.values(finderRoutes))assert.ok(domains.includes(new URL(url).hostname));
  writes=[];await hit(rpc("tools/call"));assert.equal(writes[0].params[1],"openscholarshipframework.org");
});
