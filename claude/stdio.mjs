// Claude Desktop includes a Node runtime. Forward newline-delimited MCP messages
// to the same stateless handler shipped for ChatGPT, without a local HTTP listener.
import worker from "./worker.mjs";
import { once } from "node:events";

async function reply(line) {
  const result = await worker.fetch(new Request("https://localhost/mcp", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: line,
  }));
  if (result.status === 202) return;
  const text = await result.text();
  const error = '{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Invalid message"}}';
  if (!process.stdout.write((text || error) + "\n")) await once(process.stdout, "drain");
}

let line = Buffer.alloc(0);
let overflow = false;
for await (const chunk of process.stdin) {
  let start = 0;
  while (start < chunk.length) {
    const end = chunk.indexOf(10, start);
    const part = chunk.subarray(start, end === -1 ? chunk.length : end);
    if (line.length + part.length > 65536) overflow = true;
    if (!overflow) line = Buffer.concat([line, part]);
    if (end === -1) break;
    await reply(overflow ? Buffer.from("null") : line);
    start = end + 1;
    line = Buffer.alloc(0);
    overflow = false;
  }
}
if (line.length || overflow) await reply(overflow ? Buffer.from("null") : line);
