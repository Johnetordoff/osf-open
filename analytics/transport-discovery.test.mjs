import {test} from "node:test";
import assert from "node:assert/strict";
import gateway from "./bundle.mjs?transport-recovery";
import native from "../study-ledger/chatgpt/worker.mjs";

for (const [label, handler, path] of [["gateway",gateway,"/mcp/registry"],["adapter",native,"/mcp"]]) {
  test(label + " metadata, origin refusal and protocol recovery stay out of research usage", async t => {
    const fetch = t.mock.method(globalThis,"fetch",async () => {throw Error("unexpected upstream")});
    const writes=[];
    const env={DB:{prepare(sql){return {bind(...params){return {sql,params}}}},async batch(rows){writes.push(...rows)}}};
    const send = async (method, headers={}, msg) => {
      const jobs=[];
      const req=new Request("https://example.org"+path,{method,headers:{"content-type":"application/json","user-agent":"OSF-regression-healthcheck/1.0",...headers},body:msg&&JSON.stringify(msg)});
      const res=await handler.fetch(req,env,{waitUntil:p=>jobs.push(p)});
      await Promise.all(jobs);
      return res;
    };
    for (const method of ["HEAD","OPTIONS"]) {
      const r=await send(method,{origin:"https://example.org"});
      assert.equal(r.status,204);
      assert.equal(r.body,null);
      assert.equal(r.headers.get("accept-post"),"application/json");
      assert.match(r.headers.get("allow"),/POST/);
      assert.equal(writes.length,0);
    }
    for(const method of ["HEAD","OPTIONS","POST"]){
      const r=await send(method,{origin:"https://untrusted.invalid"});
      assert.equal(r.status,403);
      assert.equal(r.headers.has("access-control-allow-origin"),false);
    }
    const stream=await send("GET",{accept:"text/event-stream"});
    assert.equal(stream.status,405);assert.equal(stream.headers.get("allow"),"POST");
    const rpc=(method,extra={})=>send("POST",{}, {jsonrpc:"2.0",method,params:{},...extra});
    const bad=await (await rpc("notifications/initialized",{id:1})).json();
    assert.equal(bad.error.code,-32600);assert.match(bad.error.message,/without an id/i);
    assert.equal((await rpc("notifications/initialized")).status,202);
    const wrong=await (await rpc("unknown-private-input",{id:2})).json();
    assert.equal(wrong.error.code,-32601);assert.match(wrong.error.message,/params.name/);
    assert.equal((await (await rpc("tools/list",{id:3})).json()).result.tools.length,5);
    assert.equal(fetch.mock.callCount(),0);
    assert.ok(!JSON.stringify(writes).includes("unknown-private-input"));
    assert.equal(writes.filter(x=>x.sql.includes("quality_daily")).length,0);
  });
}
