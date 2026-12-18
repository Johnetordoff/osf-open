// Package a Cloudflare Pages advanced-mode entry point, with no private Site metadata.
// Run build.mjs first. Only the public worker bundle and a static fallback are copied.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const src = await readFile(dist + "server/index.js","utf8");
const worker = src.replace("export default {", "const handler = {") + `
// Shared per runtime instance. No user keys, IPs or external stores.
let minute = -1, reads = 0;
const limiter = { async limit() {
  const now = Math.floor(Date.now() / 60000);
  if (now !== minute) { minute = now; reads = 0; }
  return {success: ++reads <= 15};
}};
export default {
  fetch(request, env) {
    return handler.fetch(request, {PUBLIC_HOST:"1", LOOKUPS:limiter,
      OPENAI_CHALLENGE:env?.OPENAI_CHALLENGE});
  }
};
`;
const mod = await import("data:text/javascript;base64,"+Buffer.from(worker).toString("base64"));
const url = "https://example.org/mcp";
const call = (method, params={}) => mod.default.fetch(new Request(url,{
  method:"POST", headers:{"content-type":"application/json"},
  body: JSON.stringify({jsonrpc:"2.0", id:1, method, params})
}));
assert.equal((await (await call("tools/list")).json()).result.tools.length,5);
for(let i=0;i<15;i++) assert.equal((await call("tools/call")).status,200);
assert.equal((await call("tools/call")).status,429);
assert.equal((await call("tools/list")).status,200);
const html = await (await mod.default.fetch(new Request("https://example.org/"))).text();
assert.ok(html.includes("Study Ledger"));
await mkdir(dist+"pages",{recursive:true});
await writeFile(dist+"pages/_worker.js",worker);
await writeFile(dist+"pages/index.html",html);
console.log("Pages bundle verified, including shared request limit.");
