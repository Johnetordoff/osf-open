import {readFile,writeFile} from "node:fs/promises";
import {resolve} from "node:path";
const root=process.cwd();
const read=p=>readFile(resolve(root,p),"utf8");
const [collector,adapter,osf,tools]=await Promise.all([read("analytics/collector.mjs"),read("study-ledger/chatgpt/worker.mjs"),read("study-ledger/chatgpt/osf.mjs"),read("study-ledger/tools.json")]);
const head=adapter.split("const repo =")[0].replace(/^import .*;\n/gm,"");
if(!head.includes("async function dispatch("))throw Error("Study Ledger adapter structure changed");
let c=collector.replaceAll('version:"1.0.0"','version:"1.0.4"');
const start=c.indexOf("let response;try{response=await upstream("),end=c.indexOf("    if(actual){",start);
if(start<0||end<0)throw Error("Collector dispatch insertion point missing");
c=c.slice(0,start)+`let response;
    if (actual && !capacity()) return json({error:"Research lookup capacity reached"},429);
    try {const reply=await rpcDispatch(msg);response=reply===null?new Response(null,{status:202}):Response.json(reply);}
    catch {return json({error:"Study Ledger request unavailable"},503);}
`+c.slice(end);
const bundle=`const rpcDispatch=(()=>{\nconst tools=${tools.trim()};\n${osf.replace(/^export /gm,"")}\n${head}\nreturn dispatch;\n})();\nlet start=0,count=0;
function capacity(){const t=Date.now();if(t-start>=60000){start=t;count=0;}return ++count<=15;}\n${c}`;
await writeFile(resolve(root,"analytics/bundle.mjs"),bundle);
