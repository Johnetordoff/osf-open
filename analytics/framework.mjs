// Fixed read-only checks. Never accept a destination, identifier or headers from a caller.
export const frameworkCron = "4,9,14,20 * * * *";
const probeMinutes = [4, 9, 14, 20];
const qaAgent = "OSF-regression-healthcheck/1.0";
const gatewayHost = "https://open-scholarship-analytics.john-e-tordoff.workers.dev";
const projectsHost = "https://osf.openscholarshipframework.org";
const toolNames = ["osf_search","osf_fetch","osf_contributors","osf_files","osf_compare"];
const pagesToCheck = [
  ["projects-readiness", projectsHost + "/healthz/", text => text.trim() === "OK"],
  ["projects-sign-in", projectsHost + "/", text =>
    text.includes('action="/oauth/start/"') && text.includes('method="post"') &&
    text.includes('name="csrfmiddlewaretoken"') && text.includes("Sign in with OSF UAT1") &&
    text.includes("Sign in without GitHub")],
  ["osf-open-example","https://osf-open-research.johnetordoff.chatgpt.site/example",
    text => text.includes("The preprint links to this registration.") && text.includes("18 calendar days")],
  ["framework-home","https://openscholarshipframework.org/",
    text => text.includes('id="checks-score"') && text.includes("osf-open-research.johnetordoff.chatgpt.site/checks")],
];

async function smallReply(response) {
  const reader = response.body?.getReader();
  if (!reader) throw Error("empty");
  const decoder = new TextDecoder("utf-8",{fatal:true});
  let remaining = 256 * 1024, text = "";
  try {
    for (;;) {
      const {done,value} = await reader.read();
      if (done) return text + decoder.decode();
      remaining -= value.byteLength;
      if (remaining < 0) { await reader.cancel(); throw Error("large"); }
      text += decoder.decode(value, {stream:true});
    }
  } finally { reader.releaseLock(); }
}

// A route is usable only after successful discovery and a matching public record.
export async function checkIntegration(name, handle, env, external = fetch) {
  let status = 0, phase = "page";
  const outcome = reason => ({name, phase, status, reason});
  const tasks = [];
  try {
    const page = pagesToCheck.find(([label]) => label === name);
    if (page) {
      const response = await external(new Request(page[1], {
        redirect:"manual", headers:{"user-agent":qaAgent}, signal:AbortSignal.timeout(85000)
      }));
      status = response.status;
      if (status !== 200) {await response.body?.cancel(); return outcome("http");}
      return outcome(page[2](await smallReply(response)) ? "pass" : "content");
    }
    const legacy = name === "study-ledger-pages";
    const target = legacy ? "https://study-ledger-research.pages.dev/mcp" : gatewayHost + "/mcp/" + name;
    for (const method of ["tools/list","tools/call"]) {
      phase = method === "tools/list" ? "discovery" : "record";
      status = 0;
      const id = "framework-" + phase;
      const params = phase === "record" ?
        {name:"osf_fetch",arguments:{kind:"project",identifier:"4827u"}} : {};
      const request = new Request(target, {
        method:"POST", redirect:"manual", signal:AbortSignal.timeout(25000),
        headers:{"content-type":"application/json","accept":"application/json, text/event-stream",
          "user-agent":qaAgent, "mcp-protocol-version":"2025-11-25"},
        body:JSON.stringify({jsonrpc:"2.0",method,id,params})
      });
      const response = legacy ? await external(request) :
        await handle(request,env,{waitUntil:job=>tasks.push(job)});
      status = response.status;
      if (status !== 200) {await response.body?.cancel();return outcome("http");}
      const obj = JSON.parse(await smallReply(response));
      if (obj?.jsonrpc !== "2.0" || obj.id !== id || "error" in obj || !obj.result) return outcome("protocol");
      const meta = obj.result._meta;
      if (meta?.rateLimited === true || meta?.diagnosticReason === "tool_rate_limit") {
        const retry = meta.retryAfterSeconds;
        return {...outcome("content"), throttled:true,
          ...(Number.isSafeInteger(retry) && retry >= 0 ? {retryAfterSeconds:retry} : {})};
      }
      if (phase === "discovery") {
        const list = obj.result.tools;
        if (!Array.isArray(list) || list.length !== toolNames.length ||
          !toolNames.every(tool => list.some(t=>t?.name === tool && t.annotations?.readOnlyHint === true &&
            t.annotations?.destructiveHint === false && t.inputSchema?.type === "object")))
          return outcome("schema");
      } else {
        const result = obj.result, record = result.structuredContent;
        if (result.isError !== false || record?.kind !== "project" || record.id !== "4827u" ||
            record.withdrawn !== false || typeof record.title !== "string" || !record.title.trim() ||
            result.content?.[0]?.type !== "text" || result.content[0].text !== JSON.stringify(record))
          return outcome("content");
      }
    }
    return outcome("pass");
  } catch { return outcome(status === 200 ? "content" : "network"); }
  finally { await Promise.allSettled(tasks); }
}

export function frameworkGroup(clients, minute) {
  const index = probeMinutes.indexOf(minute);
  if (index < 0) return [];
  // Registry has its own five-operation run at :17. Exercise every other gateway
  // route once, spreading requests across separate lookup windows.
  const routes = clients.filter(name=>name!=="registry").concat("study-ledger-pages");
  return [pagesToCheck[index][0], ...routes.filter((_,i)=> i % probeMinutes.length === index)];
}

export async function runFrameworkGroup(handle,env,clients,scheduledTime) {
  const time = new Date(scheduledTime);
  const names = frameworkGroup(clients,time.getUTCMinutes());
  const slot = Math.floor(scheduledTime/3600000) % 168;
  await Promise.all(names.map(async name => {
    const row = await checkIntegration(name,handle,env);
    await env.DB.prepare(`
      INSERT INTO framework_check_history(integration,slot,checked_at,phase,http_status,reason)
      VALUES (?,?,?,?,?,?)
      ON CONFLICT(integration,slot) DO UPDATE SET checked_at=excluded.checked_at,phase=excluded.phase,
        http_status=excluded.http_status,reason=excluded.reason
      WHERE excluded.checked_at>framework_check_history.checked_at
    `).bind(name,slot,time.toISOString(),row.phase,row.status,row.reason).run();
  }));
}
