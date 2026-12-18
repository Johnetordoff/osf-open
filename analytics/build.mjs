import {readFile,writeFile} from "node:fs/promises";
import {resolve} from "node:path";
const root=process.cwd();
const read=p=>readFile(resolve(root,p),"utf8");
const [collector,adapter,osf,tools]=await Promise.all([read("analytics/collector.mjs"),read("study-ledger/chatgpt/worker.mjs"),read("study-ledger/chatgpt/osf.mjs"),read("study-ledger/tools.json")]);
const head=adapter.split("const repo =")[0].replace(/^import .*;\n/gm,"");
if(!head.includes("async function dispatch("))throw Error("Study Ledger adapter structure changed");
const marker="export default makeHandler();";
if(collector.split(marker).length!==2)throw Error("Collector default transport insertion point missing");
// Preserve the deployed self-contained dispatcher and 15-call/minute ceiling while
// routing all results, including 429 and 503, through the shared diagnostics path.
const c=collector.replace(marker,"export default makeHandler(localDispatch);");
const bundle=`const rpcDispatch=(()=>{
const tools=${tools.trim()};
${osf.replace(/^export /gm,"")}
${head}
return dispatch;
})();
let start=0,count=0;
function capacity(){const t=Date.now();if(t-start>=60000){start=t;count=0;}return ++count<=15;}
async function localDispatch(_,options){
  const msg=JSON.parse(options.body);
  const actual=msg?.method==="tools/call"&&msg.jsonrpc==="2.0"&&Object.hasOwn(msg,"id");
  if(actual&&!capacity())return Response.json({error:"Research lookup capacity reached"},{status:429,headers:{"retry-after":"60"}});
  try{const reply=await rpcDispatch(msg);return reply===null?new Response(null,{status:202}):Response.json(reply);}
  catch{return Response.json({error:"Study Ledger request unavailable"},{status:503});}
}
${c}`;
await writeFile(resolve(root,"analytics/bundle.mjs"),bundle);
