import {readFile,writeFile} from "node:fs/promises";
import {resolve} from "node:path";
const root=process.cwd();
const read=p=>readFile(resolve(root,p),"utf8");
const [collector,checks,adapter,osf,tools]=await Promise.all([read("analytics/collector.mjs"),read("analytics/checks.mjs"),read("study-ledger/chatgpt/worker.mjs"),read("study-ledger/chatgpt/osf.mjs"),read("study-ledger/tools.json")]);
const gate=await read("study-ledger/chatgpt/provider-gate.mjs");
const engine=await read("study-ledger/review/engine.mjs");
const head=adapter.split("const repo =")[0].replace(/^import .*;\n/gm,"");
if(!head.includes("async function dispatch("))throw Error("Study Ledger adapter structure changed");
const marker="export default makeHandler();";
if(collector.split(marker).length!==2)throw Error("Collector default transport insertion point missing");
// Preserve the deployed self-contained dispatcher and 15-call/minute ceiling while
// routing all results, including 429 and 503, through the shared diagnostics path.
const framework=await read("analytics/framework.mjs");
const frameworkImport='import {frameworkCron, runFrameworkGroup} from "./framework.mjs";';
if(collector.split(frameworkImport).length!==2)throw Error("Framework checks insertion point missing");
const checksImport='import {runRegistryChecks, readRegistryChecks} from "./checks.mjs";';
if(collector.split(checksImport).length!==2)throw Error("Collector status module insertion point missing");
const routesImport='import {finderRoutes} from "./finder-routes.mjs";';
if(collector.split(routesImport).length!==2)throw Error("Finder route table insertion point missing");
const routes=await read("analytics/finder-routes.mjs");
const feedbackImport='import {feedbackPlugin} from "./feedback-plugins.mjs";';
if(collector.split(feedbackImport).length!==2)throw Error("Feedback plugin list insertion point missing");
const feedback=await read("analytics/feedback-plugins.mjs");
const c=collector.replace(marker,"export default makeHandler(localDispatch);")
  .replace(routesImport,()=>routes.replace(/^export /gm,""))
  .replace(feedbackImport,()=>feedback.replace(/^export /gm,""))
  .replace(frameworkImport,()=>framework.replace(/^import .*$/gm,"").replace(/^export /gm,""))
  .replace(checksImport,()=>checks.replace(/^import .*$/gm,"").replace(/^export /gm,""));
const bundle=`${gate.replace(/^export /gm,"")}
const rpcDispatch=(()=>{
const tools=${tools.trim()};
const compareEvidence=(()=>{${engine.replace(/^export /gm,"")}
return compareEvidence;})();
${osf.replace(/^import .*$/gm,"").replace(/^export /gm,"")}
${head}
// Mirror the native adapter. Count only schema-valid lookup attempts.
function spendsBudget(msg) {
  if (msg?.method !== "tools/call" || msg.jsonrpc !== "2.0" ||
      !(typeof msg.id === "string" || Number.isSafeInteger(msg.id))) return false;
  const spec = tools.find(t => t.name === msg.params?.name);
  return Boolean(spec && validArgs(spec.inputSchema, msg.params.arguments));
}
return {dispatch, spendsBudget};
})();
let start=0,count=0;
function capacity(){const t=Date.now();if(t-start>=60000){start=t;count=0;}return ++count<=15;}
async function localDispatch(target,options,env){
  // Study Ledger runs in-process. Allowlisted Finder routes go to their hosted Site.
  if(target!=="https://study-ledger-research.pages.dev/mcp")return fetch(target,options);
  const msg=JSON.parse(options.body);
  const actual=rpcDispatch.spendsBudget(msg);
  if(actual&&!capacity())return Response.json({error:"Research lookup capacity reached"},{status:429,headers:{"retry-after":"60"}});
  // Only the gateway sets this internal marker. An excluded check is one-shot.
  const allowShortRetry=options.headers?.["user-agent"]!=="OSF-gateway-healthcheck/1.0";
  try{const reply=await rpcDispatch.dispatch(msg,allowShortRetry,options.headers?.["mcp-protocol-version"],providerGate(env?.DB));const wait=reply?.result?._meta?.retryAfterSeconds;const headers=Number.isSafeInteger(wait)&&wait>0?{"Retry-After":String(wait)}:{};return reply===null?new Response(null,{status:202}):Response.json(reply,{headers});}
  catch{return Response.json({error:"Study Ledger request unavailable"},{status:503});}
}
${c}`;
await writeFile(resolve(root,"analytics/bundle.mjs"),bundle);

