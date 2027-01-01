import {frameworkCron, runFrameworkGroup} from "./framework.mjs";
import {runRegistryChecks, readRegistryChecks} from "./checks.mjs";
import {finderRoutes} from "./finder-routes.mjs";
import {feedbackPlugin} from "./feedback-plugins.mjs";
const accountClients=["chatgpt","chatgpt-live","claude","claude-duet","claude-code","claude-desktop","codex","gemini-cli","deepseek","copilot","cursor","vscode","registry","antigravity","unattributed"];
const accountHex=x=>typeof x==="string" && /^[a-f0-9]{64}$/.test(x);
async function accountHmac(secret,text){
 if(!secret)throw Error("Account measurement unavailable");
 const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
 return Array.from(new Uint8Array(await crypto.subtle.sign("HMAC",key,new TextEncoder().encode(text))),v=>v.toString(16).padStart(2,"0")).join("");
}
async function accountPseudonym(secret,client,id){return accountHmac(secret,"account-v1|"+client+"|"+id);}
async function accountLink(secret,client,id,qa=false,expires=Math.floor(Date.now()/1000)+90*86400){
 if(!accountClients.includes(client))throw Error("Unknown integration");
 const sub=await accountPseudonym(secret,client,id), payload=["v1",client,expires,sub,qa?"q":"n"].join(".");
 return payload+"."+await accountHmac(secret,"link|"+payload);
}
async function accountClaim(secret,token,client){
 if(!secret||typeof token!=="string"||token.length>300)return null;
 const [v,c,expiry,sub,mode,sig,...rest]=token.split(".");
 if(rest.length||v!=="v1"||c!==client||!accountClients.includes(c)||!/^\d{10}$/.test(expiry)||Number(expiry)<=Math.floor(Date.now()/1000)||Number(expiry)>Math.floor(Date.now()/1000)+91*86400||!accountHex(sub)||!accountHex(sig)||!["q","n"].includes(mode))return null;
 const expected=await accountHmac(secret,"link|"+[v,c,expiry,sub,mode].join("."));let diff=0;for(let i=0;i<64;i++)diff|=expected.charCodeAt(i)^sig.charCodeAt(i);
 return diff?null:{digest:sub,qa:mode==="q",source:"linked"};
}

const qualityTools=["biorxiv_search","biorxiv_record","medrxiv_search","medrxiv_record","osf_search","osf_fetch","osf_files","osf_contributors","osf_compare","osf_edit_status","osf_edit_read","osf_edit_preview","osf_edit_review","osf_edit_apply","osf_edit_cancel"];
const qualityOutcomes=["success","tool_error","protocol_error","rate_limited","unavailable"];
const qualityLatency=["lt250ms","250-999ms","1-4.99s","5s_plus","unknown"];
const feedbackPurposes=["find_research","read_study","compare_research","browse_files","edit_metadata","publish_research","other"];
const feedbackRatings=["helpful","partly","not_helpful"];
const feedbackIssues=["none","accuracy","missing_results","speed","usability","access","other"];
const safeOperation=n=>qualityTools.includes(n)?n:"other";
const safeLatency=ms=>!Number.isFinite(ms)||ms<0?"unknown":ms<250?"lt250ms":ms<1000?"250-999ms":ms<5000?"1-4.99s":"5s_plus";
function validQuality(q){return q&&typeof q==="object"&&[...qualityTools,"other"].includes(q.operation)&&qualityOutcomes.includes(q.outcome)&&qualityLatency.includes(q.latency);}

// Fixed diagnostic categories only; never retain input, RPC IDs, messages or payloads.
const rpcCodes=new Set([-32700,-32600,-32601,-32602,-32603,...Array.from({length:100},(_,i)=>-32099+i)]);
const rpcReason = code => ({[-32700]:"rpc_parse_error",[-32600]:"invalid_request",[-32601]:"unknown_method",[-32603]:"rpc_internal_error"})[code] || (code>=-32099&&code<=-32000?"rpc_server_error":"unrecognized_rpc_code");
const transportReasons={method_not_allowed:405,sse_not_supported:405,origin_not_allowed:403,unsupported_media_type:415,invalid_json:400,oversized_message:413,invalid_message:400,http_rate_limit:429,upstream_http:503};
const transportDiagnostic=(reason,status,code=0)=>({reason,status,code});
const object=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
const publicTools=new Set(["osf_search","osf_fetch","osf_files","osf_contributors","osf_compare"]);
const toolReasons=new Set(["invalid_identifier","record_unavailable","record_mismatch","invalid_response","response_too_large","upstream_http","upstream_network","tool_rate_limit","tool_error","upstream_503","provider_cooldown"]);
function searchIssue(msg){
  if(!publicTools.has(msg?.params?.name))return "unknown_tool";
  const a=msg.params.arguments;
  if(!object(a))return "arguments_not_object";
  if(msg?.params?.name!=="osf_search")return "invalid_params";
  if(!Object.hasOwn(a,"kind"))return "missing_kind";
  if(!["project","registration","preprint"].includes(a.kind))return "invalid_kind";
  if(!Object.hasOwn(a,"query"))return "missing_query";
  if(typeof a.query!=="string"||a.query.length<1||a.query.length>200)return "invalid_query";
  for(const [k,max] of [["limit",10],["page",1000]])if(Object.hasOwn(a,k)&&(!Number.isInteger(a[k])||a[k]<1||a[k]>max))return k==="limit"?"invalid_limit":"invalid_page";
  if(Object.keys(a).some(k=>!["kind","query","limit","page"].includes(k)))return "unexpected_argument";
  return "invalid_params";
}
const searchHints={unknown_tool:"Unknown tool. Refresh tools/list and use the exact advertised name and schema: osf_search, osf_fetch, osf_files, osf_contributors or osf_compare. Generic search/fetch/lookup names are not aliases.",arguments_not_object:"Supply an arguments object.",missing_kind:"Supply kind and query. Choose project, registration or preprint. Example arguments {\"kind\":\"project\",\"query\":\"reproducibility\"}. See tools/list.",invalid_kind:"kind must be project, registration or preprint. For OSF nodes use project. See tools/list for examples.",missing_query:"Supply query as a non-empty string.",invalid_query:"query must contain 1 to 200 characters.",invalid_limit:"limit must be an integer from 1 to 10.",invalid_page:"page must be an integer from 1 to 1000.",unexpected_argument:"Use only kind, query, limit and page.",invalid_params:"Check the input schema from tools/list."};
// This gateway serves Study Ledger. Its tool results contain text blocks and
// optionally structured output. Transport success alone is insufficient.
function validToolResult(result) {
  return (!Object.hasOwn(result, "isError") || typeof result.isError === "boolean")
    && (!Object.hasOwn(result, "structuredContent") || object(result.structuredContent))
    && Array.isArray(result.content)
    && result.content.every(block => object(block) && block.type === "text" && typeof block.text === "string");
}

// Observe a bounded copy. Cancelling one tee branch may wait for the other
// branch to finish, so never await cancellation of the telemetry reader.
async function inspectReply(response, id, streaming) {
  if (!response.ok) return {};
  if (!response.body) return {problem:"missing_result"};
  const limit = 1024 * 1024;
  let reader, timer;
  async function read() {
    const decoder = new TextDecoder("utf-8", {fatal:true});
    let size = 0, text = "", data = [], cr = false, mismatch = false;
    for (;;) {
      const {value,done} = await reader.read();
      if (done) {
        if (streaming) return {problem:mismatch ? "response_id_mismatch" : "missing_result"};
        return {result:JSON.parse(text + decoder.decode())};
      }
      size += value.byteLength;
      if (size > limit) return {problem:"inspection_limit"};
      const chunk = decoder.decode(value, {stream:true});
      if (!streaming) { text += chunk; continue; }
      // Dispatch only complete SSE events. A stream may also carry comments,
      // server requests, progress notifications and replies to other requests.
      for (const ch of chunk) {
        const skip = cr && ch === "\n";
        cr = ch === "\r";
        if (skip) continue;
        if (!cr && ch !== "\n") { text += ch; continue; }
        const line = text;
        text = "";
        if (line === "data" || line.startsWith("data:")) data.push(line.slice(5).replace(/^ /,""));
        if (line || !data.length) continue;
        const message = data.join("\n");
        data = [];
        if (!message) continue;
        const result = JSON.parse(message);
        if (!object(result) || Object.hasOwn(result,"method") || !Object.hasOwn(result,"id")) continue;
        if (result.id === id) return {result};
        mismatch = true;
      }
    }
  }
  try {
    reader = response.clone().body.getReader();
    const deadline = new Promise(resolve => {
      timer = setTimeout(() => resolve({problem:"inspection_timeout"}), 5000);
    });
    return await Promise.race([read(), deadline]);
  } catch {
    return {problem:"invalid_json"};
  } finally {
    clearTimeout(timer);
    if (reader) reader.cancel().catch(() => {});
  }
}

function diagnose(msg,response,result,elapsed,problem,finder=false){
  const quality={operation:safeOperation(msg?.params?.name),outcome:"protocol_error",latency:safeLatency(elapsed)};
  let reason="missing_result",code=0;
  const status=response?.status??0;
  if(!response){quality.outcome="unavailable";reason="upstream_network";}
  else if(!response.ok){quality.outcome=status===429?"rate_limited":"unavailable";reason=status===429?"http_rate_limit":"upstream_http";}
  else if(problem){reason=problem;}
  else if(!object(result)||result.jsonrpc!=="2.0"){reason="invalid_envelope";}
  else if(result.id!==msg.id){reason="response_id_mismatch";if(result.id===null&&result.error?.code===-32600&&typeof msg.id!=="string"&&!Number.isSafeInteger(msg.id)){reason="invalid_request_id";code=-32600;}}
  else if(object(result.error)){code=rpcCodes.has(result.error.code)?result.error.code:0;reason=code===-32602?(finder?"invalid_params":searchIssue(msg)):rpcReason(code);}
  else if(Object.hasOwn(result,"error") || Object.hasOwn(result,"method")){reason="invalid_envelope";}
  else if(object(result.result)){
    if(result.result.isError===true){quality.outcome="tool_error";reason=result.result._meta?.upstreamStatus===503&&result.result._meta?.diagnosticReason==="upstream_http"?"upstream_503":toolReasons.has(result.result._meta?.diagnosticReason)?result.result._meta.diagnosticReason:result.result._meta?.rateLimited===true?"tool_rate_limit":"tool_error";}
    else if(!validToolResult(result.result)){reason="invalid_tool_result";}
    else{quality.outcome="success";return {quality,diagnostic:null};}
  }
  return {quality,diagnostic:{reason,code,status,...(reason==="unknown_tool"&&!finder?{unknownNameHint:unknownHint(msg?.params?.name)}:{})}};
}
const OSF = "openscholarshipframework.org";
const UPSTREAM = "https://study-ledger-research.pages.dev/mcp";
export const clients = ["chatgpt","chatgpt-live","claude","claude-duet","claude-code","codex","gemini-cli","deepseek","copilot","cursor","vscode","registry","antigravity","claude-desktop","unattributed"];
const preprintSites = {
  biorxiv:{domain:"biorxiv-finder.johnetordoff.chatgpt.site",normal:"BIORXIV_INGEST_TOKEN",qa:"BIORXIV_QA_INGEST_TOKEN"},
  medrxiv:{domain:"medrxiv-finder.johnetordoff.chatgpt.site",normal:"MEDRXIV_INGEST_TOKEN",qa:"MEDRXIV_QA_INGEST_TOKEN"}
};
// Hosted Finder Sites reached through /finder/<plugin>/mcp/<platform>. Only listed upstreams are proxied.
const finderDomains = [...new Set(Object.values(finderRoutes).map(url=>new URL(url).hostname))];
export const domains = [OSF,...finderDomains,...Object.values(preprintSites).map(site=>site.domain),"study-ledger-research.pages.dev","vhsark.com","johntordoff.com","osf.openscholarshipframework.org","git.openscholarshipframework.org","zenodo.openscholarshipframework.org","api.openscholarshipframework.org"];
const kinds = ["tool_call","page_view","download","referral","protocol_request"];
const base = {"cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer"};
const json = (value,status=200) => Response.json(value,{status,headers:base});
const now = () => new Date().toISOString().slice(0,10);
function validToken(a,b) {
  if (!a || !b || a.length!==b.length) return false;
  let v=0; for(let i=0;i<a.length;i++) v|=a.charCodeAt(i)^b.charCodeAt(i); return v===0;
}
function auth(req,key) {return validToken(req.headers.get("authorization"),"Bearer "+key) && Boolean(key);}
async function body(req,limit=65536) {
  if (+req.headers.get("content-length")>limit) throw Error("too large");
  const parts=[];let n=0;
  const rd=req.body?.getReader(); if(!rd) throw Error("missing");
  while(true){const {done,value}=await rd.read();if(done)break;n+=value.length;if(n>limit){await rd.cancel();throw Error("too large");}parts.push(value);}
  const bytes=new Uint8Array(n);let i=0;for(const p of parts){bytes.set(p,i);i+=p.length;}
  return JSON.parse(new TextDecoder().decode(bytes));
}
async function digest(id,domain,client,env) {
  if (!env.INSTALL_SALT || typeof id!=="string" || !/^[a-f0-9]{32}$/i.test(id)) return null;
  const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(env.INSTALL_SALT),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
  const data=new TextEncoder().encode(now().slice(0,7)+"|"+domain+"|"+client+"|"+id.toLowerCase());
  const signed=await crypto.subtle.sign("HMAC",key,data);
  return [...new Uint8Array(signed)].map(x=>x.toString(16).padStart(2,"0")).join("");
}
function qualityStatement(env,day,{domain,client,qa=false,bot=false,quality}) {
  if(!validQuality(quality))return null;
  return env.DB.prepare("INSERT INTO quality_daily(day,domain,client,operation,outcome,latency,traffic,events) VALUES(?,?,?,?,?,?,?,1) ON CONFLICT(day,domain,client,operation,outcome,latency,traffic) DO UPDATE SET events=events+1").bind(day,domain,client,quality.operation,quality.outcome,quality.latency,qa?"qa":bot?"crawler":"normal");
}
// Trusted native Site ingestion; reject arbitrary text, extra dimensions, and contradictory outcomes.
function nativeDiagnostic(x){
  const d=x.diagnostic,q=x.quality;
  if(x.domain!==OSF || x.success || !validQuality(q) || !["tool_call","protocol_request"].includes(x.kind))return null;
  const beta=x.client==="chatgpt-editor-beta";
  if(!beta && x.client!=="chatgpt-live")return null;
  // Earlier Beta senders omitted status and reason for failed public reads.
  if(beta && x.kind==="tool_call" && publicTools.has(q.operation) && q.outcome==="tool_error" &&
     !Object.hasOwn(x,"diagnostic"))return {reason:"tool_error",code:0,status:0};
  if(!object(d)||Object.keys(d).length!==3||!Number.isInteger(d.status)||typeof d.reason!=="string"||!Object.hasOwn(d,"code"))return null;
  if(x.kind==="protocol_request" && q.operation==="other" && d.code===0){
    if(q.outcome==="rate_limited" && d.reason==="http_rate_limit" && d.status===429)
      return {reason:d.reason,code:0,status:429};
    if(beta && q.outcome==="unavailable" && d.reason==="internal_error" && d.status===500)
      return {reason:d.reason,code:0,status:500};
  }
  if(x.kind==="protocol_request" && q.operation==="other" && q.outcome==="protocol_error"){
    const transport=Object.hasOwn(transportReasons,d.reason) && transportReasons[d.reason]===d.status;
    const access=beta && d.reason==="unauthorized" && d.status===401;
    const validCode=d.code===0 || (d.reason==="invalid_json" && d.code===-32700) ||
      (d.reason==="invalid_message" && d.code===-32600);
    if((transport||access) && validCode)return {reason:d.reason,code:d.code,status:d.status};
  }
  if(x.kind==="protocol_request"&&d.status===200&&q.operation==="other"&&q.outcome==="protocol_error"&&(d.code===0||rpcCodes.has(d.code))&&(d.reason===rpcReason(d.code)||d.code===-32602&&d.reason==="invalid_params"))return {reason:d.reason,code:d.code,status:200};
  if(x.kind!=="tool_call"||d.status!==200)return null;
  if(beta && !publicTools.has(q.operation) && q.outcome==="tool_error" && d.reason!=="tool_error")return null;
  if(q.outcome==="tool_error"&&toolReasons.has(d.reason)&&d.code===0)return {reason:d.reason,code:0,status:200};
  if(q.outcome==="protocol_error"&&d.reason==="rpc_error"&&(d.code===0||rpcCodes.has(d.code)))return {reason:"rpc_error",code:d.code,status:200};
  return null;
}
function diagnosticStatement(env,day,{domain,client,qa=false,bot=false,quality,diagnostic}){
  if(!diagnostic)return null;
  return env.DB.prepare("INSERT INTO error_daily(day,domain,client,operation,traffic,reason,rpc_code,http_status,events) VALUES(?,?,?,?,?,?,?,?,1) ON CONFLICT(day,domain,client,operation,traffic,reason,rpc_code,http_status) DO UPDATE SET events=events+1").bind(day,domain,client,quality.operation,qa?"qa":bot?"crawler":"normal",diagnostic.reason,diagnostic.code,diagnostic.status);
}
const httpMethods = new Set(["GET","HEAD","POST","DELETE","OPTIONS","PUT","PATCH"]);
const rpcMethods = new Set(["tools/call","tools/list","ping","initialize","server/discover",
  "resources/list","resources/templates/list","resources/read","resources/subscribe","resources/unsubscribe",
  "prompts/list","prompts/get","completion/complete","logging/setLevel","roots/list",
  "subscriptions/listen","notifications/initialized","notifications/cancelled","notifications/roots/list_changed"]);
// Only exact general-purpose names from a finite allowlist can produce a hint.
// No arbitrary names, parameters, identities, or hashes are retained.
const unknownNameHints = new Map([
  ["search","unknown_generic_search"],["fetch","unknown_generic_fetch"],
  ["lookup","unknown_generic_lookup"],["record","unknown_generic_record"],
  ["list_tools","unknown_discovery_name"]
]);
const unknownHint = name => typeof name !== "string" || !name ? "unknown_missing_name" : unknownNameHints.get(name) || "other";
const bucket = (values, value) => values.has(value) ? value : value == null || value === "unknown" ? "unknown" : "other";

// These are overlapping details of a failed attempt, never extra attempts or distinct people.
// Keep only an hourly count. A verified digest participates solely in the opt-out predicate.
function failureStatement(env, event, hour) {
  const {domain,client,kind,quality,diagnostic,qa,bot,account,method,rpc} = event;
  const source = qa ? "verified_qa" : bot ? "automation_hint" :
    account?.source === "native" ? "native_account" :
    account?.source === "linked" ? "linked_account" : "unknown";
  const checkOptOut = source === "native_account" || source === "linked_account";
  return env.DB.prepare(`INSERT INTO failure_hourly(
      hour,domain,client,kind,operation,reason,http_status,rpc_code,method,rpc,evidence,events)
    VALUES(?,?,?,?,?,?,?,?,?,?,
      CASE WHEN EXISTS(SELECT 1 FROM account_opt_out WHERE client=? AND digest=?)
        THEN 'unknown' ELSE ? END,1)
    ON CONFLICT DO UPDATE SET events=events+1`).bind(
      hour,domain,client,kind,diagnostic?.reason==="unknown_tool" && ([...unknownNameHints.values(),"unknown_missing_name"]).includes(diagnostic.unknownNameHint) ? diagnostic.unknownNameHint : safeOperation(quality?.operation),diagnostic?.reason ?? "unspecified",
      diagnostic?.status ?? 0,diagnostic?.code ?? 0,bucket(httpMethods,method),bucket(rpcMethods,rpc),
      client,checkOptOut ? account.digest : null,source);
}
async function record(env,event) {
  const {domain,client,kind,success,qa=false,install=null,account=null,quality=null,diagnostic=null}=event;
  // A signed QA request can also carry a health-check user agent. Count it only once.
  const bot=!qa && event.bot===true;
  if (!domains.includes(domain)||!clients.includes(client)&&client!=="website"&&client!=="chatgpt-editor"&&client!=="chatgpt-editor-beta"||!kinds.includes(kind)) throw Error("invalid dimension");
  const timestamp=new Date().toISOString(),day=timestamp.slice(0,10);
  const statements=[env.DB.prepare("INSERT INTO daily(day,domain,client,kind,attempts,successes,qa,known_bots) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(day,domain,client,kind) DO UPDATE SET attempts=attempts+excluded.attempts,successes=successes+excluded.successes,qa=qa+excluded.qa,known_bots=known_bots+excluded.known_bots").bind(day,domain,client,kind,qa||bot?0:1,qa||bot||!success?0:1,qa?1:0,bot?1:0)];
  // Explicit opt-in only. Monthly rotation avoids indefinite cross-period identity.
  if(!qa&&!bot&&success&&kind==="tool_call"&&install){
    const h=await digest(install,domain,client,env);
    if(h) statements.push(env.DB.prepare("INSERT INTO installations(day,domain,client,digest,calls) VALUES(?,?,?,?,1) ON CONFLICT(day,domain,client,digest) DO UPDATE SET calls=calls+1").bind(day,domain,client,h));
  }
  // Only successful tool use counts. Native account hashes arrive from the authenticated Site; linked hashes are verified signed tokens.
  if(!bot&&success&&kind==="tool_call"&&account&&accountHex(account.digest)&&["native","linked"].includes(account.source)&&(!qa||account.source==="linked")) {
    const traffic=qa?"qa":"normal";
    statements.push(env.DB.prepare("INSERT INTO account_daily(day,domain,client,digest,source,traffic,calls) SELECT ?,?,?,?,?,?,1 WHERE NOT EXISTS (SELECT 1 FROM account_opt_out WHERE client=? AND digest=?) ON CONFLICT(day,domain,client,digest,source,traffic) DO UPDATE SET calls=calls+1").bind(day,domain,client,account.digest,account.source,traffic,client,account.digest));
  }
  const q=qualityStatement(env,day,{domain,client,qa,bot,quality});if(q&&kind==="tool_call")statements.push(q);
  const d=diagnosticStatement(env,day,{domain,client,qa,bot,quality,diagnostic});if(d&&["tool_call","protocol_request"].includes(kind))statements.push(d);
  if(!success && (kind==="tool_call" || kind==="protocol_request"))
    statements.push(failureStatement(env,event,timestamp.slice(0,13)+":00:00Z"));
  await env.DB.batch(statements);
  // Additional aggregate evidence, gated until free quota and disclosure are qualified.
  // The account digest is used solely for the existing opt-out predicate, never stored here.
  if(env.USAGE_SUCCESS_EVIDENCE==="1" && success && kind==="tool_call"){
    const exact=event.plugin && Object.hasOwn(finderRoutes,event.plugin) &&
      new URL(finderRoutes[event.plugin]).hostname===domain ? event.plugin : "";
    const source=qa?"verified_qa":bot?"automation_hint":
      accountHex(account?.digest) && account.source==="native"?"native_account":
      accountHex(account?.digest) && account.source==="linked"?"linked_account":"unknown";
    const checkOptOut=source==="native_account"||source==="linked_account";
    try {
      await env.DB.prepare(`INSERT INTO success_evidence_daily(day,domain,plugin,client,operation,evidence,events)
        VALUES(?,?,?,?,?,CASE WHEN EXISTS(SELECT 1 FROM account_opt_out WHERE client=? AND digest=?) THEN 'unknown' ELSE ? END,1)
        ON CONFLICT DO UPDATE SET events=events+1`).bind(day,domain,exact,client,safeOperation(quality?.operation),
        client,checkOptOut?account.digest:null,source).run();
    } catch { /* Best effort: legacy measurements and delivery must survive. */ }
  }
  // Exact gateway route identity is not a guess from a shared domain.
  // Keep this additive write separate so a missing migration cannot erase legacy data.
  if(event.plugin && Object.hasOwn(finderRoutes,event.plugin) &&
      new URL(finderRoutes[event.plugin]).hostname===domain &&
      ["tool_call","protocol_request"].includes(kind)) {
    const traffic=qa?"qa":bot?"crawler":"normal";
    const outcome=success?"success":qualityOutcomes.includes(quality?.outcome)&&quality.outcome!=="success"?quality.outcome:"tool_error";
    const latency=qualityLatency.includes(quality?.latency)?quality.latency:"unknown";
    try {
      await env.DB.prepare("INSERT INTO plugin_daily(day,plugin,domain,client,kind,traffic,outcome,latency,events) VALUES(?,?,?,?,?,?,?,?,1) ON CONFLICT DO UPDATE SET events=events+1")
        .bind(day,event.plugin,domain,client,kind,traffic,outcome,latency).run();
    } catch { /* Best effort; preserve research delivery and legacy measurement. */ }
  }
}
// Client-reported, opt-in workflow summaries; no session or account identifier
// is written. A signed linked measurement claim is required for every report.
const workflowSteps=new Set(["search","retrieve","files","contributors","compare","edit","publish"]);
const workflowConversion=(steps,complete)=>{
  if(!complete)return "incomplete";
  const search=steps.indexOf("search");
  if(search<0)return "no_search";
  return steps.slice(search+1).includes("retrieve")?"converted":"search_no_retrieval";
};
async function workflowReport(req,env,client,plugin,domain){
  if(env.USAGE_WORKFLOW!=="1")return json({error:"Workflow reporting unavailable"},503);
  if(!clients.includes(client)||bots.test(req.headers.get("user-agent")||""))return json({error:"Not found"},404);
  if(req.headers.has("origin")&&req.headers.get("origin")!==new URL(req.url).origin)return json({error:"Origin not allowed"},403);
  if(req.headers.get("content-type")?.split(";")[0].trim().toLowerCase()!=="application/json")return json({error:"Expected JSON"},415);
  const claim=await accountClaim(env.ACCOUNT_KEY,req.headers.get("x-osf-account-measurement"),client);
  if(!claim)return json({error:"Signed measurement link required"},401);
  let x;
  try{
    x=await body(req,512);
    if(!object(x)||Object.keys(x).sort().join(",")!=="complete,consent,steps"||
      x.consent!==true||typeof x.complete!=="boolean"||!Array.isArray(x.steps)||
      x.steps.length<1||x.steps.length>6||x.steps.some((v,i)=>!workflowSteps.has(v)||v===x.steps[i-1]))throw Error();
  }catch{return json({error:"Invalid workflow summary"},400);}
  const qa=claim.qa||auth(req,env.QA_TOKEN)||auth(req,env.QUALITY_TEST_TOKEN);
  try{
    await env.DB.prepare(`INSERT INTO workflow_daily(day,domain,plugin,client,sequence,conversion,traffic,reports)
      SELECT ?,?,?,?,?,?,?,1 WHERE NOT EXISTS (SELECT 1 FROM account_opt_out WHERE client=? AND digest=?)
      ON CONFLICT DO UPDATE SET reports=reports+1`).bind(now(),domain,plugin,client,x.steps.join(">"),
      workflowConversion(x.steps,x.complete),qa?"qa":"normal",client,claim.digest).run();
    return json({ok:true},202);
  }catch{return json({error:"Workflow reporting unavailable"},503);}
}
async function stats(env,days) {
  const from=new Date(Date.now()-(days-1)*86400000).toISOString().slice(0,10);
  const month=now().slice(0,7)+"-01";const since=from>month?from:month;
  const accountFrom=[from,new Date(Date.now()-34*86400000).toISOString().slice(0,10)].sort().at(-1);
  const [daily,active,accounts,quality,feedback,errors,evidence]=await Promise.all([
    env.DB.prepare("SELECT day,domain,client,kind,attempts,successes,qa,known_bots FROM daily WHERE day>=? ORDER BY day,domain,client,kind").bind(from).all(),
    env.DB.prepare("SELECT domain,client,COUNT(*) AS active_installations,SUM(CASE WHEN days>1 THEN 1 ELSE 0 END) AS repeat_installations FROM (SELECT domain,client,digest,COUNT(DISTINCT day) AS days FROM installations WHERE day>=? GROUP BY domain,client,digest) GROUP BY domain,client").bind(since).all(),
    env.DB.prepare("SELECT domain,client,source,traffic,COUNT(*) AS distinct_accounts,SUM(calls) AS account_calls,SUM(CASE WHEN days>1 THEN 1 ELSE 0 END) AS returning_accounts FROM (SELECT domain,client,source,traffic,digest,COUNT(DISTINCT day) AS days,SUM(calls) AS calls FROM account_daily WHERE day>=? GROUP BY domain,client,source,traffic,digest) GROUP BY domain,client,source,traffic").bind(accountFrom).all(),
    env.DB.prepare("SELECT domain,client,operation,outcome,latency,traffic,SUM(events) AS events FROM quality_daily WHERE day>=? GROUP BY domain,client,operation,outcome,latency,traffic").bind(from).all(),
    env.DB.prepare("SELECT domain,client,purpose,rating,issue,traffic,COUNT(*) AS votes FROM feedback_vote WHERE day>=? GROUP BY domain,client,purpose,rating,issue,traffic").bind(accountFrom).all(),
    env.DB.prepare("SELECT domain,client,operation,traffic,reason,rpc_code,http_status,SUM(events) AS events FROM error_daily WHERE day>=? GROUP BY domain,client,operation,traffic,reason,rpc_code,http_status").bind(from).all(),
    env.DB.prepare("SELECT hour,domain,client,kind,operation,reason,http_status,rpc_code,method,rpc,evidence,events FROM failure_hourly WHERE hour>=? ORDER BY hour DESC,domain,client,kind,operation,reason,evidence").bind(accountFrom+"T00:00:00Z").all()
  ]);
  // Missing migration/failed read is unavailable, never an empty observed window.
  let pluginMetrics=null;
  try {
    const result=await env.DB.prepare("SELECT plugin,domain,client,kind,traffic,outcome,latency,SUM(events) AS events,MIN(day) AS first_day,MAX(day) AS last_day FROM plugin_daily WHERE day>=? GROUP BY plugin,domain,client,kind,traffic,outcome,latency ORDER BY plugin,client,kind,traffic,outcome,latency").bind(from).all();
    if(Array.isArray(result.results)) pluginMetrics=result.results;
  } catch {}
  let successEvidence=null;
  if(env.USAGE_SUCCESS_EVIDENCE==="1"){
    try{
      const result=await env.DB.prepare("SELECT domain,plugin,client,operation,evidence,SUM(events) AS events,MIN(day) AS first_day,MAX(day) AS last_day FROM success_evidence_daily WHERE day>=? GROUP BY domain,plugin,client,operation,evidence ORDER BY domain,plugin,client,operation,evidence").bind(accountFrom).all();
      if(Array.isArray(result.results))successEvidence=result.results;
    } catch {}
  }
  let workflowMetrics=null;
  if(env.USAGE_WORKFLOW==="1"){
    try{
      const result=await env.DB.prepare("SELECT domain,plugin,client,sequence,conversion,traffic,SUM(reports) AS reports FROM workflow_daily WHERE day>=? GROUP BY domain,plugin,client,sequence,conversion,traffic ORDER BY domain,plugin,client,sequence,conversion,traffic").bind(accountFrom).all();
      if(Array.isArray(result.results))workflowMetrics=result.results;
    }catch{}
  }
  return {workflow_metrics:workflowMetrics,workflow_enabled:env.USAGE_WORKFLOW==="1",workflow_window_from:accountFrom,workflow_source:"consented_client_report",success_evidence:successEvidence,success_evidence_window_from:accountFrom,success_evidence_enabled:env.USAGE_SUCCESS_EVIDENCE==="1",plugin_metrics:pluginMetrics,plugin_metrics_source:"finder_gateway_only",version:"1.3.2",window_days:days,from,to:now(),installation_window_from:since,daily:daily.results,active:active.results,accounts:accounts.results,quality:quality.results,feedback:feedback.results,errors:errors.results,failure_evidence:evidence.results,failure_window_from:accountFrom,account_window_from:accountFrom,coverage:"Since deployment; platform routes identify requested routing label, not verified provider identity. Native authenticated accounts and voluntarily linked accounts are distinct account counts, not people or provider account IDs; offline and unlinked users remain unmeasured."};
}
const privacy="Study Ledger measurement gateway: anonymous counts of MCP tool attempts, successful HTML page responses and rejected protocol requests by day and requested platform route. No query content, OSF records, IP address, user-agent string, email, raw account IDs, account credentials, or raw installation IDs are stored. Native signed-in OSF Open and Editor Beta calls measure distinct site-scoped accounts using a keyed pseudonym unless opted out in the Site account preferences. Other platforms can voluntarily link a signed-in ChatGPT account at https://osf-open-research.johnetordoff.chatgpt.site/account-link and use its scoped measurement header. Linked accounts are not provider-account identity or unique people. Account daily pseudonyms are retained for 35 days; opted-out pseudonyms are kept solely to honor that choice. If a client explicitly sends X-Analytics-Opt-In: 1 and a random 32-hex installation ID, a monthly HMAC pseudonym measures opt-in installations (not people), retained up to 35 days. Remove headers or use the original endpoint to opt out of installation measurement. Identified QA and known crawlers are excluded from adoption counts. Unidentified automation may remain. Quality metrics use fixed operation types, outcome labels, coarse duration buckets, standard JSON-RPC codes and reserved server-error codes, HTTP statuses and fixed diagnostic reasons; no argument values, research queries, request IDs, arbitrary error text or records. For up to 35 days, hourly failure counts include standard method categories and evidence of a signed-in or voluntarily linked account, verified QA, possible automation or unknown origin. No identifier is stored with failures. When enabled, a separate 35-day aggregate counts successful tool calls by the same evidence categories, fixed operation, requested platform route and exact Finder route if known. It stores no identifiers or inputs. The private report also counts measured accounts active on more than one UTC day within its window; these are account-platform-domain pairs, not unique people. Linking is optional and opted-out accounts remain unattributed. An account does not prove a human initiated a request. The optional plugin form records only selected answers about task completion, accuracy and relevance, improvements, plugin, optional platform and a keyed daily account code for up to 35 days. It uses Cloudflare Turnstile and excludes owner, QA and identified automated traffic. Earlier optional feedback is a signed-in visitor-selected purpose, helpfulness and issue category; a separate keyed daily pseudonym prevents duplicate votes and is retained up to 35 days. No feedback is required to use research tools. Cloudflare and OSF process network data separately. The scoped bioRxiv and medRxiv Finder event routes record only per-product ChatGPT-route aggregate tool outcomes and latency buckets; no identities or installations are measured by these routes. Signed QA events are excluded from adoption. Unclassified automation can remain in anonymous traffic. Finder routes at /finder/<plugin>/mcp/<platform> forward requests unchanged to that Finder's hosted service and record the same daily aggregates, quality categories and optional opt-in installation pseudonyms, under the Finder's domain and the requested platform route. The gateway additionally records allowlisted Finder plugin IDs with fixed traffic, outcome and latency categories; no prompts or user identifiers. Direct and offline routes are not attributed by this measure. Optional workflow summaries from compatible clients require explicit consent and a signed measurement link. They record only up to six successful operation categories and completion status, grouped by requested plugin/platform and UTC day for up to 35 days. No session ID, account digest, prompts, identifiers, results or argument values are stored with summaries. A completed workflow counts as converted when a successful search precedes successful retrieval; it does not prove the retrieved record was a search result. Incomplete or truncated reports are excluded from the conversion denominator. Reports are client-reported, not unique sessions or people. Removing consent stops further reports.";
// Separate signed-in product survey. Only the trusted Site submits the fixed choices.
// Per-account daily hashes are specific to one plugin and never used for usage metrics.
const surveyKeys="accurate,bot,client,day,digest,found,improve,plugin,proof,qa";
const surveyFound=["","yes","partly","no"];
const surveyAccurate=["","yes","partly","no","unsure"];
const surveyImprove=["","accuracy","missing_results","relevance","speed","usability","access","language","other"];
async function surveyIngest(req,env){
  if(!auth(req,env.INGEST_TOKEN)||auth(req,env.QA_TOKEN)||auth(req,env.QUALITY_TEST_TOKEN))return json({error:"Unauthorized"},401);
  if(!env.FEEDBACK_TURNSTILE)return json({error:"Unavailable"},503);
  let x;
  try{x=await body(req,3200);}catch{return json({error:"Invalid response"},400);}
  if(!object(x)||Object.keys(x).sort().join(",")!==surveyKeys||x.qa!==false||x.bot!==false||
    !feedbackPlugin(x.plugin,env)||!accountHex(x.digest)||x.day!==now()||![...clients,"chatgpt-editor-beta"].includes(x.client)||
    !surveyFound.includes(x.found)||!surveyAccurate.includes(x.accurate)||!surveyImprove.includes(x.improve)||
    !(x.found||x.accurate||x.improve)||typeof x.proof!=="string"||!x.proof||x.proof.length>2048)return json({error:"Invalid response"},400);
  try{
    const r=await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({secret:env.FEEDBACK_TURNSTILE,response:x.proof}),signal:AbortSignal.timeout(5000)});
    if(!r.ok)throw Error();
    const v=await r.json();
    if(v.success!==true||v.hostname!=="osf-open-research.johnetordoff.chatgpt.site"||v.action!=="plugin_feedback"||v.cdata!==x.plugin||v.metadata?.ephemeral_id==="test"||v["testing-metadata"])return json({error:"Verification failed"},403);
    await env.DB.prepare("INSERT INTO plugin_feedback_v2(day,plugin,digest,client,found,accurate,improve,traffic) VALUES(?,?,?,?,?,?,?,'verified') ON CONFLICT(day,plugin,digest) DO UPDATE SET client=excluded.client,found=excluded.found,accurate=excluded.accurate,improve=excluded.improve WHERE plugin_feedback_v2.traffic='verified'").bind(x.day,x.plugin,x.digest,x.client,x.found,x.accurate,x.improve).run();
    return json({ok:true},202);
  }catch{return json({error:"Feedback unavailable"},503);}
}
const bots=/\b(?:googlebot|bingbot|duckduckbot|yandexbot|baiduspider|uptimerobot|healthcheck)\b/i;
export function makeHandler(upstream=fetch) {
 // Only our own scheduler can supply this in-process marker. Never send QA
 // credentials to an external target or trust a caller-provided header as proof.
 const scheduledProbe = Symbol();
 const probe = (req,env,ctx) => handler.fetch(req,env,ctx,scheduledProbe);
 const handler = {
  async fetch(req,env,ctx={waitUntil:p=>p.catch(()=>{})},source) {
    const u=new URL(req.url),p=u.pathname;
    if(p==="/checks.json"&&req.method==="GET") {
      const snapshot = await readRegistryChecks(env);
      const response = json(snapshot, snapshot.checked_at === null ? 503 : 200);
      // Only this public six-field summary is readable by the project homepage.
      response.headers.set("access-control-allow-origin", "https://openscholarshipframework.org");
      return response;
    }
    if(p==="/health"&&req.method==="GET") return json({ok:true,version:"1.3.2"});
    if(p==="/privacy"&&req.method==="GET") return new Response(privacy,{headers:{...base,"content-type":"text/plain; charset=utf-8"}});
    if(p==="/stats"&&req.method==="GET") {
      if(!auth(req,env.READ_TOKEN)) return json({error:"Unauthorized"},401);
      const days=Number(u.searchParams.get("days")||30);if(![7,30,90].includes(days))return json({error:"Choose 7, 30 or 90 days"},400);
      try{return json(await stats(env,days));}catch{return json({error:"Analytics temporarily unavailable"},503);}
    }
    if(p==="/account-preference"&&req.method==="POST"){
      if(!auth(req,env.INGEST_TOKEN))return json({error:"Unauthorized"},401);
      try{const x=await body(req,1000);if(!accountHex(x.digest)||!([...clients,"chatgpt-editor-beta"].includes(x.client))||typeof x.optOut!=="boolean")throw Error();
        if(x.optOut)await env.DB.batch([env.DB.prepare("INSERT OR IGNORE INTO account_opt_out(client,digest) VALUES(?,?)").bind(x.client,x.digest),env.DB.prepare("DELETE FROM account_daily WHERE client=? AND digest=?").bind(x.client,x.digest)]);
        else await env.DB.prepare("DELETE FROM account_opt_out WHERE client=? AND digest=?").bind(x.client,x.digest).run();
        return json({ok:true},200);
      }catch{return json({error:"Preference unavailable"},400);}
    }
    if(p==="/plugin-feedback"&&req.method==="POST")return surveyIngest(req,env);
    if(p==="/feedback"&&req.method==="POST"){
      if(!auth(req,env.INGEST_TOKEN)&&!auth(req,env.QUALITY_TEST_TOKEN))return json({error:"Unauthorized"},401);
      try{
        const x=await body(req,1024);if(!accountHex(x.digest)||![...clients,"chatgpt-editor-beta"].includes(x.client)||!feedbackPurposes.includes(x.purpose)||!feedbackRatings.includes(x.rating)||!feedbackIssues.includes(x.issue)||typeof x.qa!=="boolean")throw Error();
        const qa=x.qa||auth(req,env.QUALITY_TEST_TOKEN);
        await env.DB.prepare("INSERT INTO feedback_vote(day,domain,client,digest,purpose,rating,issue,traffic) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(day,domain,client,digest,traffic) DO UPDATE SET purpose=excluded.purpose,rating=excluded.rating,issue=excluded.issue").bind(now(),OSF,x.client,x.digest,x.purpose,x.rating,x.issue,qa?"qa":"normal").run();
        return json({ok:true},202);
      }catch{return json({error:"Invalid feedback"},400);}
    }
    // Narrow Site-specific ingest. A caller cannot select a provider, client,
    // identity, QA status or stored text in the request body.
    if(p.startsWith("/finder-event/")&&req.method==="POST") {
      const slug=p.slice("/finder-event/".length);
      if(!Object.hasOwn(preprintSites,slug))return json({error:"Not found"},404);
      const site=preprintSites[slug];
      const matched=Object.values(preprintSites).flatMap(s=>[s.normal,s.qa]).filter(k=>auth(req,env[k]));
      if(matched.length!==1||![site.normal,site.qa].includes(matched[0]))return json({error:"Unauthorized"},401);
      let event;
      try {
        const x=await body(req,512);
        if(!object(x)||Object.keys(x).length!==3||
          !Object.keys(x).every(k=>["operation","outcome","latency"].includes(k))||
          ![slug+"_search",slug+"_record"].includes(x.operation)||!validQuality(x))throw Error();
        const success=x.outcome==="success";
        const reason=({tool_error:"tool_error",protocol_error:"invalid_request",rate_limited:"tool_rate_limit",unavailable:"record_unavailable"})[x.outcome];
        event={domain:site.domain,client:"chatgpt-live",kind:"tool_call",success,
          qa:matched[0]===site.qa,quality:{operation:x.operation,outcome:x.outcome,latency:x.latency},
          diagnostic:reason?{reason,code:0,status:200}:null,method:"POST",rpc:"tools/call"};
      }catch{return json({error:"Invalid event"},400);}
      try{await record(env,event);return json({ok:true},202);}
      catch{return json({error:"Analytics temporarily unavailable"},503);}
    }
    // Explicit consented summaries for an exact allowlisted route, independent of research calls.
    const workflowRoute=/^\/finder\/([a-z0-9-]{1,80})\/workflow-summary\/([a-z-]{1,24})$/.exec(p);
    if(req.method==="POST"&&workflowRoute){
      const [,plugin,client]=workflowRoute;
      if(!Object.hasOwn(finderRoutes,plugin))return json({error:"Not found"},404);
      return workflowReport(req,env,client,plugin,new URL(finderRoutes[plugin]).hostname);
    }
    if(req.method==="POST"&&p.startsWith("/workflow-summary/"))
      return workflowReport(req,env,p.slice("/workflow-summary/".length),"",OSF);
    if(p==="/record"&&req.method==="POST") {
      if(!auth(req,env.INGEST_TOKEN)) return json({error:"Unauthorized"},401);
      let x;try{x=await body(req,2048);if(!x||typeof x.success!=="boolean"||x.qa!==undefined&&typeof x.qa!=="boolean")throw Error();
        const native=["chatgpt-live","chatgpt-editor-beta"].includes(x.client)&&x.domain===OSF&&accountHex(x.accountDigest)?{digest:x.accountDigest,source:"native"}:null;
        await record(env,{domain:x.domain,client:x.client,kind:x.kind,success:x.success,qa:x.qa===true,bot:x.bot===true,install:x.optIn===true?x.installation:null,account:native,method:x.method,rpc:x.rpc,quality:validQuality(x.quality)?x.quality:null,diagnostic:nativeDiagnostic(x)});
        return json({ok:true},202);
      }catch{return json({error:"Invalid or unavailable record"},400);}
    }
    // A Finder route names an allowlisted plugin and a platform label. Callers cannot choose an upstream URL.
    const finderRoute=/^\/finder\/([a-z0-9-]{1,80})\/mcp\/([a-z-]{1,24})$/.exec(p);
    let client,target=UPSTREAM,domain=OSF;
    if(finderRoute){
      if(!Object.hasOwn(finderRoutes,finderRoute[1])||!clients.includes(finderRoute[2]))return json({error:"Not found"},404);
      [client,target]=[finderRoute[2],finderRoutes[finderRoute[1]]];domain=new URL(target).hostname;
    } else {
      if(!p.startsWith("/mcp/")||!clients.includes(p.slice(5)))return json({error:"Not found"},404);
      client=p.slice(5);
    }
    const finder=domain!==OSF;
    const claim=await accountClaim(env.ACCOUNT_KEY,req.headers.get("x-osf-account-measurement"),client);
    const qa=source===scheduledProbe||auth(req,env.QA_TOKEN)||auth(req,env.QUALITY_TEST_TOKEN)||claim?.qa===true,bot=bots.test(req.headers.get("user-agent")||"");
    const started=Date.now();
    const context={domain,client,plugin:finderRoute?.[1],qa,bot,account:claim,method:req.method};
    // Rejected transport/protocol traffic is separate from tool adoption. No raw values.
    const protocolFailure=(reason,status,code=0)=>{
      const quality={operation:"other",outcome:status===429?"rate_limited":"protocol_error",latency:safeLatency(Date.now()-started)};
      return record(env,{...context,kind:"protocol_request",success:false,quality,diagnostic:transportDiagnostic(reason,status,code)});
    };
    const failure=(...args)=>ctx.waitUntil(protocolFailure(...args).catch(()=>{}));
    const reject=(reason,status,message,code=0)=>{failure(reason,status,code);return Response.json({error:message},{status,headers:{...base,"accept-post":"application/json"}});};
    // Only message POSTs reach dispatch. Metadata requests do not use the
    // research budget, credit adoption, or authorize a cross-origin POST.
    if(req.headers.has("origin")&&req.headers.get("origin")!==u.origin)
      return reject("origin_not_allowed",403,"Origin not allowed. Use a same-origin client or a trusted server connection.");
    if(req.method==="HEAD"||req.method==="OPTIONS")
      return new Response(null,{status:204,headers:{...base,allow:"POST, HEAD, OPTIONS","accept-post":"application/json"}});
    if(req.method!=="POST"){
      const sseProbe=req.method==="GET"&&(req.headers.get("accept")||"").split(",").some(t=>t.trim().split(";")[0].trim().toLowerCase()==="text/event-stream");
      failure(sseProbe?"sse_not_supported":"method_not_allowed",405);
      return Response.json({error:"This stateless MCP endpoint accepts POST JSON-RPC only. Start with initialize or server/discover, then tools/list. Server-initiated SSE is not supported."},{status:405,headers:{...base,allow:"POST","accept-post":"application/json"}});
    }
    if(req.headers.get("content-type")?.split(";")[0].trim().toLowerCase()!=="application/json")return reject("unsupported_media_type",415,"Expected JSON");
    let msg;try{msg=await body(req);}catch(e){return e?.message==="too large"?reject("oversized_message",413,"Oversized JSON"):reject("invalid_json",400,"Invalid JSON",-32700);}
    if(!object(msg))return reject("invalid_message",400,"Invalid message",-32600);
    context.rpc=bucket(rpcMethods,msg.method);
    const actual=msg.method==="tools/call"&&msg.jsonrpc==="2.0"&&Object.hasOwn(msg,"id");
     const forwarded={"content-type":"application/json","accept":"application/json, text/event-stream"};
     for(const k of ["mcp-session-id","mcp-protocol-version"])if(req.headers.has(k))forwarded[k]=req.headers.get(k);
     // Synthetic health checks remain excluded at both gateway and upstream.
     if(qa||bot)forwarded["user-agent"]="OSF-gateway-healthcheck/1.0";
     let response;try{response=await upstream(target,{method:"POST",headers:forwarded,body:JSON.stringify(msg),redirect:"error"},env);}
     catch{if(actual){const {quality,diagnostic}=diagnose(msg,null,null,Date.now()-started,undefined,finder);ctx.waitUntil(record(env,{...context,kind:"tool_call",success:false,quality,diagnostic}).catch(()=>{}));}else failure("upstream_http",503);return json({error:finder?"Finder upstream unavailable":"Study Ledger upstream unavailable"},503);}
    const streaming = response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() === "text/event-stream";
    const measure = ({result,problem}) => {
      if (actual) {
        const {quality,diagnostic} = diagnose(msg,response,result,Date.now()-started,problem,finder);
        const write = record(env,{...context,kind:"tool_call",success:quality.outcome==="success",
          install:req.headers.get("x-analytics-opt-in")==="1"?req.headers.get("x-analytics-installation"):null,
          quality,diagnostic});
        return {write,diagnostic};
      }
      // Successful handshake/list/ping and notifications are not adoption.
      if (!response.ok) return {write:protocolFailure(response.status===429?"http_rate_limit":"upstream_http",response.status)};
      if (problem) return {write:protocolFailure(problem,response.status)};
      if (object(result?.error)) {
        const code=rpcCodes.has(result.error.code)?result.error.code:0;
        return {write:protocolFailure(code===-32602?"invalid_params":rpcReason(code),response.status,code)};
      }
      if (!object(result)||result.jsonrpc!=="2.0"||!object(result.result)||result.id!==msg.id)
        return {write:protocolFailure("invalid_envelope",response.status)};
      return {};
    };
    if (actual || response.status !== 202) {
      const inspection = inspectReply(response,msg.id,streaming);
      if (streaming) {
        // Return the original response immediately, even if the stream stays open.
        ctx.waitUntil(inspection.then(reply => measure(reply).write).catch(() => {}));
      } else {
        // JSON errors can carry safe corrective hints. Never await a storage write.
        const reply = await inspection;
        const {write,diagnostic} = measure(reply);
        if (write) ctx.waitUntil(write.catch(() => {}));
        if (!finder&&diagnostic?.code===-32602&&Object.hasOwn(searchHints,diagnostic.reason)) {
          const h=new Headers(base);h.set("content-type","application/json");for(const k of ["mcp-session-id","mcp-protocol-version","retry-after"])if(response.headers.has(k))h.set(k,response.headers.get(k));
          return new Response(JSON.stringify({jsonrpc:"2.0",id:reply.result.id,error:{code:-32602,message:diagnostic.reason==="invalid_params"&&publicTools.has(msg.params?.name)&&msg.params.name!=="osf_search"?
            (msg.params.name==="osf_compare"?"Supply registration and preprint as public IDs or clean links; check tools/list.":"Supply kind and identifier from the chosen osf_search result’s lookup object. For listings, use an integer limit of 1 to 10. Omit folder_id at the root and use only a returned folder ID for osf_files. See tools/list for examples."):searchHints[diagnostic.reason],data:{reason:diagnostic.reason,...(diagnostic.reason==="unknown_tool"?{availableTools:[...publicTools]}:{})}}}),{status:response.status,headers:h});
        }
      }
    }
    const headers=new Headers(base);for(const k of ["content-type","retry-after","mcp-session-id","mcp-protocol-version"])if(response.headers.has(k))headers.set(k,response.headers.get(k));
    return new Response(response.body,{status:response.status,headers});
  },
  async scheduled(event,env,ctx) {
    // Cloudflare may dispatch later than scheduled. Use the original UTC tick for routing.
    const {cron, scheduledTime} = event;
    if (!Number.isSafeInteger(scheduledTime)) return;
    const tick = new Date(scheduledTime);
    if (cron === frameworkCron) {
      ctx.waitUntil(runFrameworkGroup(probe,env,clients,scheduledTime));
      return;
    }
    if (tick.getUTCMinutes() !== 17) return;
    const retention = tick.getUTCHours() === 3;
    // Accept the previous trigger while the hourly configuration propagates.
    if (cron !== "17 * * * *" && !(retention && cron === "17 3 * * *")) return;
    ctx.waitUntil(runRegistryChecks(probe,env,scheduledTime));
    if (!retention) return;
    const cutoff=new Date(scheduledTime-35*86400000).toISOString().slice(0,10);
    ctx.waitUntil(Promise.all([env.DB.batch([
      env.DB.prepare("DELETE FROM installations WHERE day<?").bind(cutoff),
      env.DB.prepare("DELETE FROM account_daily WHERE day<?").bind(cutoff),
      env.DB.prepare("DELETE FROM feedback_vote WHERE day<?").bind(cutoff),
      // Daily cleanup keeps at most 35 days, including the interval to the next run.
      env.DB.prepare("DELETE FROM failure_hourly WHERE hour<?").bind(new Date(scheduledTime-34*86400000).toISOString()),
    ]),
    // Kept out of the batch so a missing migration cannot stop the other cleanup.
    Promise.resolve().then(()=>env.DB.prepare("DELETE FROM success_evidence_daily WHERE day<?")
      .bind(new Date(scheduledTime-34*86400000).toISOString().slice(0,10)).run()).catch(()=>{}),
    Promise.resolve().then(()=>env.DB.prepare("DELETE FROM workflow_daily WHERE day<?")
      .bind(new Date(scheduledTime-34*86400000).toISOString().slice(0,10)).run()).catch(()=>{}),
    env.DB.prepare("DELETE FROM plugin_feedback_v2 WHERE day<?")
      .bind(new Date(scheduledTime-34*86400000).toISOString().slice(0,10)).run().catch(()=>{}),
    ]));
  }
 };
 return handler;
}
export default makeHandler();

