import {finders as collections} from './adapters.mjs';
import {finders as r1} from './r1.mjs';
const finders={...collections,...r1};
const productTitle=cfg=>cfg.title.endsWith(' Finder')?cfg.title:'Finder for '+cfg.title;
const supported=['2025-03-26','2025-06-18','2025-11-25','2026-07-28'];
const responseHeaders={'cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer'};
const html=body=>new Response('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Open Scholarship R1 Repository MCP Finders</title><style>body{max-width:52em;margin:3vw auto;padding:1rem;font:1.1rem/1.65 system-ui;color:#153e35;background:#f7faf8}h1{font:2.5rem Georgia,serif}a{color:#1b6d59}code{overflow-wrap:anywhere}</style>'+body,{headers:{...responseHeaders,'content-type':'text/html; charset=utf-8','content-security-policy':"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"}});
async function bodyJSON(req){
 if(Number(req.headers.get('content-length')||0)>16000)throw Error('size');
 const r=req.body?.getReader();if(!r)throw Error('body');let bytes=0;const chunks=[];
 for(;;){const {done,value}=await r.read();if(done)break;bytes+=value.length;if(bytes>16000){await r.cancel();throw Error('size')}chunks.push(value)}
 const data=new Uint8Array(bytes);let pos=0;for(const c of chunks){data.set(c,pos);pos+=c.length}
 return JSON.parse(new TextDecoder().decode(data))
}
const nope=(status=404)=>new Response(null,{status,headers:responseHeaders});
export default {async fetch(req,env){
 const url=new URL(req.url),path=url.pathname;
 if(path==='/'&&req.method==='GET'){
  return html('<h1>R1 Repository Finders</h1><p>Independent public metadata tools by John Tordoff. Not university services or endorsed by the institutions.</p><p>Connect any compatible MCP client using Streamable HTTP. Search and exact lookup are read-only; only public keywords. Each search scans one bounded collection page or one public index. No guarantee of complete coverage. Candidate beta routes.</p><ul>'+Object.entries(finders).map(([id,{cfg}])=>'<li><a href="'+(cfg.home??'https://'+cfg.host+'/'+cfg.series+'/')+'">'+productTitle(cfg)+'</a> — <code>'+url.origin+'/'+id+'/mcp</code></li>').join('')+'</ul><p>Anonymous calls are measured only as aggregate quality counts, not unique people. No queries, account IDs or IP addresses are retained by this worker. Public collection pages may be reused for up to seven days. Declared QA is counted separately. Provider limits are shared; retry later when throttled.</p><a href="https://openscholarshipframework.org/about/">About Open Scholarship Framework</a>');
 }
 const match=/^\/([a-z]+)\/mcp$/.exec(path);
 const f=match&&Object.hasOwn(finders,match[1])?finders[match[1]]:null;if(!f)return nope();
 // MCP specifies Origin validation to prevent DNS rebinding. Same-origin browser requests only.
 const origin=req.headers.get('origin');
 if(origin&&origin!==url.origin)return nope(403);
 if(req.method!=='POST')return new Response(null,{status:405,headers:{...responseHeaders,allow:'POST'}});
 if(!/^application\/json(?:;|$)/i.test(req.headers.get('content-type')||''))return nope(415);
 const msg=await bodyJSON(req).catch(()=>null);
 if(!msg||Array.isArray(msg)||msg.jsonrpc!=='2.0'||typeof msg.method!=='string')return f.bad(null,-32600,'Invalid request');
 const {id,method,params}=msg;
 if(!Object.hasOwn(msg,'id')){
  if(method==='notifications/initialized'||method==='notifications/cancelled')return new Response(null,{status:202,headers:responseHeaders});
  return f.bad(null,-32600,'Invalid notification');
 }
 if(typeof id!=='string'&&!Number.isSafeInteger(id))return f.bad(null,-32600,'Invalid request ID');
 if(method==='initialize')return f.ok(id,{protocolVersion:supported.includes(params?.protocolVersion)?params.protocolVersion:'2025-11-25',capabilities:{tools:{}},serverInfo:{name:f.cfg.slug,title:productTitle(f.cfg),version:'0.3.0'}});
 if(method==='server/discover')return f.ok(id,{supportedVersions:supported,capabilities:{tools:{}}});
 if(method==='ping')return f.ok(id,{});
 if(method==='tools/list')return f.ok(id,{tools:f.tools});
 if(method==='tools/call'){
  if(!params||!['search','lookup'].includes(params.name))return f.bad(id,-32602,'Choose a tool from tools/list.');
  if(!env.DB)return f.bad(id,-32000,'Service temporarily unavailable');
  return f.run(params,env,id,req);
 }
 return f.bad(id,-32601,'Unknown method');
}};
