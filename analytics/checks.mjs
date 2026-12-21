// Fixed, public fixtures only. Each tool gets its own verdict, independent of search order.
const registryProject = {kind: "project", identifier: "4827u"};
const registryListing = {...registryProject, limit: 2};
const registryIdentity = data => data?.kind === "project" && data.id === registryProject.identifier;
const registryRows = data => registryIdentity(data) && Array.isArray(data.results) &&
  data.results.length > 0 && data.results.length <= registryListing.limit &&
  data.results.every(row => typeof row?.name === "string" && row.name.trim());
const registryCases = [
  ["osf_search", {kind: "project", query: "reproducibility", limit: 1}, data => {
    if (!Array.isArray(data?.results) || data.results.length !== 1) return false;
    const hit = data.results[0];
    return hit?.kind === "project" && typeof hit.id === "string" && /^[a-z0-9]{5,12}$/i.test(hit.id) &&
      hit.api_url === "https://api.osf.io/v2/nodes/" + hit.id + "/" &&
      hit.lookup?.kind === hit.kind && hit.lookup?.identifier === hit.id &&
      typeof hit.title === "string" && hit.title.toLowerCase().includes("reproducibility");
  }],
  ["osf_fetch", registryProject, data => registryIdentity(data) &&
    typeof data.title === "string" && data.title.trim().length > 0 && data.withdrawn === false],
  ["osf_files", registryListing, data => registryRows(data) &&
    data.results.every(row => ["file", "folder"].includes(row.kind) && /^[a-f0-9]{24}$/.test(row.id))],
  ["osf_contributors", registryListing, data => registryRows(data) &&
    data.results.every(row => typeof row.bibliographic === "boolean")],
  ["osf_compare", {registration: "10.17605/OSF.IO/H79WS", preprint: "kqxy8_v1"}, data =>
    data?.registration?.id === "h79ws" && data.preprint?.id === "kqxy8_v1" &&
    data.link_status === "explicit" && data.publication_minus_registration_days === 18],
];

async function checkRegistryTool(handle, env, [name, args, accepts]) {
  const id = "registry-check-" + name;
  const jobs = [];
  try {
    // Invoke the same handler in-process, including rate limits and healthcheck exclusion.
    const request = new Request("https://open-scholarship-analytics.john-e-tordoff.workers.dev/mcp/registry", {
      method: "POST",
      headers: {"content-type": "application/json", "user-agent": "OSF-regression-healthcheck/1.0"},
      body: JSON.stringify({jsonrpc: "2.0", id, method: "tools/call", params: {name, arguments: args}}),
    });
    const response = await handle(request, env, {waitUntil: job => jobs.push(job)});
    if (response.status === 429) return {throttle: 429};
    if (response.status === 503) return {unavailable: 503};
    if (response.status !== 200) return false;
    const reply = await response.json();
    const result = reply?.result;
    if (result?._meta?.upstreamStatus === 503 || (result?._meta?.providerCooldown === true && result?._meta?.rateLimited !== true)) return {unavailable: 200};
    if (result?._meta?.rateLimited === true || result?._meta?.diagnosticReason === "tool_rate_limit")
      return {throttle: 200};
    return reply?.jsonrpc === "2.0" && reply.id === id && !Object.hasOwn(reply, "error") &&
      result?.isError === false && Array.isArray(result.content) && result.content.length === 1 &&
      result.content[0]?.type === "text" &&
      result.content[0].text === JSON.stringify(result.structuredContent) &&
      accepts(result.structuredContent);
  } catch {
    return false;
  } finally {
    await Promise.allSettled(jobs);
  }
}

export async function runRegistryChecks(handle, env, scheduledTime) {
  const time = new Date().toISOString();
  const flags = [];
  for (const check of registryCases) {
    const result = await checkRegistryTool(handle, env, check);
    if (result?.throttle || result?.unavailable) {
      // A partial run cannot fill a five-boolean snapshot. Preserve the actual
      // throttle privately and leave the missing scheduled slot visible.
      const at = scheduledTime ?? Date.parse(time);
      await env.DB.prepare(`
        INSERT INTO framework_check_history(integration,slot,checked_at,phase,http_status,reason)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(integration,slot) DO UPDATE SET checked_at=excluded.checked_at,
          phase=excluded.phase,http_status=excluded.http_status,reason=excluded.reason
        WHERE substr(excluded.checked_at,1,13)>substr(framework_check_history.checked_at,1,13)
      `).bind("native-registry-"+check[0]+(result.unavailable?"-unavailable":"-throttle"),Math.floor(at/3600000)%168,
        new Date(at).toISOString(),"adapter",(result.throttle||result.unavailable),(result.throttle||result.unavailable)===200?"content":"http").run();
      return;
    }
    flags.push(result ? 1 : 0);
  }
  await env.DB.prepare(`
    INSERT INTO registry_checks(id,checked_at,osf_search,osf_fetch,osf_files,osf_contributors,osf_compare)
    VALUES (1,?,?,?,?,?,?)
    ON CONFLICT(id) DO UPDATE SET
      checked_at=excluded.checked_at, osf_search=excluded.osf_search, osf_fetch=excluded.osf_fetch,
      osf_files=excluded.osf_files, osf_contributors=excluded.osf_contributors, osf_compare=excluded.osf_compare
    WHERE excluded.checked_at > registry_checks.checked_at
  `).bind(time, ...flags).run();
  // An ad hoc external verification can refresh the public snapshot without
  // overwriting the scheduled result. Each UTC tick retains its first verdict.
  if (scheduledTime === undefined) return;
  const slot = Math.floor(scheduledTime / 3600000) % 168;
  await env.DB.prepare(`
    INSERT INTO registry_check_history(slot,checked_at,osf_search,osf_fetch,osf_files,osf_contributors,osf_compare)
    VALUES (?,?,?,?,?,?,?)
    ON CONFLICT(slot) DO UPDATE SET
      checked_at=excluded.checked_at, osf_search=excluded.osf_search, osf_fetch=excluded.osf_fetch,
      osf_files=excluded.osf_files, osf_contributors=excluded.osf_contributors, osf_compare=excluded.osf_compare
    WHERE excluded.checked_at > registry_check_history.checked_at
  `).bind(slot, new Date(scheduledTime).toISOString(), ...flags).run();
}

export async function readRegistryChecks(env) {
  const unknown = {checked_at: null, osf_search: null, osf_fetch: null, osf_files: null,
    osf_contributors: null, osf_compare: null};
  try {
    const row = await env.DB.prepare(
      "SELECT checked_at,osf_search,osf_fetch,osf_files,osf_contributors,osf_compare FROM registry_checks WHERE id=1"
    ).first();
    if (typeof row?.checked_at !== "string" || row.checked_at.length !== 24 ||
        new Date(row.checked_at).toISOString() !== row.checked_at) return unknown;
    const snapshot = {checked_at: row.checked_at};
    for (const [name] of registryCases) {
      if (row[name] !== 0 && row[name] !== 1) return unknown;
      snapshot[name] = row[name] === 1;
    }
    return snapshot;
  } catch {
    return unknown;
  }
}

