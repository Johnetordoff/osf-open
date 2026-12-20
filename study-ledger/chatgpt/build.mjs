// Bundle the shared schema and adapter into a single, dependency-free Worker ES module.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import assert from "node:assert/strict";

const source = async (path) => readFile(new URL(path, import.meta.url), "utf8");
const target = process.argv[2] || fileURLToPath(new URL("../dist/server", import.meta.url));
const [schema, client, handler, owl] = await Promise.all([
  source("../tools.json"),
  source("./osf.mjs"),
  source("./worker.mjs"),
  readFile(new URL("../../marketing/finder-logos/master.png", import.meta.url)),
]);
const tools = JSON.parse(schema);
const worker =
  "const tools = " +
  JSON.stringify(tools) +
  ";\n" +
  "const compareEvidence=(()=>{" + (await source("../review/engine.mjs")).replace(/^export /gm,"") +
  "\nreturn compareEvidence;})();\n" +
  client.replace(/^import .*$/gm,"").replace(/^export /gm, "") +
  "\n" +
  handler.replace(/^import .*$/gm, "").replace("__OSF_CANONICAL_OWL_B64__", owl.toString("base64"));
const mod = await import("data:text/javascript;base64," + Buffer.from(worker).toString("base64"));
assert.equal(typeof mod.default.fetch, "function");
const request = new Request("https://example.org/mcp", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" }),
});
assert.deepEqual((await (await mod.default.fetch(request)).json()).result.tools, tools);
await mkdir(target, { recursive: true });
await writeFile(join(target, "index.js"), worker);
console.log("Built and checked", tools.length, "MCP tools.");
