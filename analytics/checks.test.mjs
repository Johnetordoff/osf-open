import assert from "node:assert/strict";
import {test} from "node:test";
import {runRegistryChecks} from "./checks.mjs";
import app from "./bundle.mjs?hourly-checks";

const names = ["osf_search", "osf_fetch", "osf_files", "osf_contributors", "osf_compare"];
const unknown = {checked_at: null, ...Object.fromEntries(names.map(name => [name, null]))};
const hour = (h, cron = "17 * * * *") => ({cron, scheduledTime: Date.UTC(2026, 11, 19, h, 17)});
function database() {
  return {
    writes: [], statements: [], history: [], row: null,
    async batch(rows) { this.statements.push(...rows); },
    prepare(sql) {
      return {
        first: async () => this.row,
        bind: (...params) => ({sql, params, run: async () => {
          if (sql.includes("INSERT INTO registry_check_history")) {
            assert.match(sql, /ON CONFLICT\(slot\) DO UPDATE/);
            this.history.push(params);
            return;
          }
          assert.match(sql, /INSERT INTO registry_checks/);
          assert.match(sql, /ON CONFLICT\(id\) DO UPDATE/);
          this.writes.push(params);
          this.row = Object.fromEntries(["checked_at", ...names].map((key, i) => [key, params[i]]));
        }}),
      };
    },
  };
}
const snapshot = DB => app.fetch(new Request("https://example.org/checks.json"), {DB});

// An invalid response fails the individual tool's fixture. A collection HTTP
// outage now correctly stops the group, so it cannot test a complete slot.
const invalidRecord = async () => Response.json({});

test("hourly production bundle verifies public tool results, excludes all five and still runs retention", async t => {
  const DB = database();
  const project = {id: "4827u", type: "nodes", attributes: {public: true, title: "Reproducibility test"}};
  const reads = [];
  t.mock.method(globalThis, "fetch", async url => {
    reads.push(url);
    const u = new URL(url);
    const routes = {
      "/v2/nodes/": [project],
      "/v2/nodes/4827u/": project,
      "/v2/nodes/4827u/files/osfstorage/": [{type: "files", id: "b".repeat(24),
        attributes: {name: "test.csv", provider: "osfstorage", kind: "file"}}],
      "/v2/nodes/4827u/contributors/": [{type: "contributors", attributes: {unregistered_contributor: "Test Person"}}],
      "/v2/registrations/h79ws/": {type: "registrations", id: "h79ws",
        attributes: {public: true, date_registered: "2026-02-01"}},
      "/v2/preprints/kqxy8_v1/": {type: "preprints", id: "kqxy8_v1",
        attributes: {public: true, date_published: "2026-02-19", prereg_links: ["10.17605/OSF.IO/H79WS"]}},
    };
    return Response.json({data: routes[u.pathname]});
  });
  const tasks = [];
  await app.scheduled(hour(3), {DB}, {waitUntil: task => tasks.push(task)});
  await Promise.all(tasks);
  assert.equal(reads.length, 8);
  assert.ok(reads.every(url => new URL(url).origin === "https://api.osf.io"));
  assert.equal(new URL(reads[0]).searchParams.get("filter[title][icontains]"), "reproducibility");
  const deletes = DB.statements.filter(row => row.sql.startsWith("DELETE FROM"));
  assert.deepEqual(deletes.map(row => row.sql.split(" ")[2]), ["installations", "account_daily", "feedback_vote", "failure_hourly"]);
  assert.equal(deletes[3].params[0], new Date(hour(3).scheduledTime - 34 * 86400000).toISOString());
  for (const row of deletes.slice(0,3)) {
    assert.equal(row.params[0], new Date(hour(3).scheduledTime - 35 * 86400000).toISOString().slice(0, 10));
  }
  const events = DB.statements.filter(row => row.sql.includes("INSERT INTO daily("));
  assert.equal(events.length, 5);
  for (const row of events) assert.deepEqual(row.params.slice(2), ["registry", "tool_call", 0, 0, 1, 0]);
  assert.deepEqual(DB.writes, [[DB.row.checked_at, 1, 1, 1, 1, 1]]);
  assert.deepEqual(DB.history, [[Math.floor(hour(3).scheduledTime / 3600000) % 168,
    "2026-12-19T03:17:00.000Z", 1, 1, 1, 1, 1]]);
  assert.equal(new Date(DB.row.checked_at).toISOString(), DB.row.checked_at);
  assert.doesNotMatch(JSON.stringify(DB), /4827u|Test Person|test.csv|h79ws|reproducibility|kqxy8/i);
  DB.row.other = "hidden data";
  const response = await snapshot(DB);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.equal(response.headers.get("access-control-allow-origin"), "https://openscholarshipframework.org");
  assert.deepEqual(await response.json(), {
    checked_at: DB.row.checked_at, osf_search: true, osf_fetch: true,
    osf_files: true, osf_contributors: true, osf_compare: true,
  });
  assert.equal(reads.length, 8, "GET must never start a probe");
});

test("wrong record, bad ID, failed read and incorrect comparison cannot produce passing checks", async () => {
  const DB = database();
  const requests = [];
  await runRegistryChecks(async request => {
    const {id, params} = await request.json();
    requests.push([new URL(request.url).pathname, request.headers.get("authorization"),
      request.headers.get("user-agent"), params.name]);
    if (params.name === "osf_files") throw Error("private upstream error");
    const data = {
      osf_search: {results: [{id: "abc12", kind: "project", title: "Reproducibility",
        lookup: {kind: "project", identifier: "abc12"}, api_url: "https://api.osf.io/v2/nodes/abc12/"}]},
      osf_fetch: {kind: "project", id: "xyz12", title: "Wrong project", withdrawn: false},
      osf_contributors: {kind: "project", id: "4827u", results: [{name: "Person", bibliographic: true}]},
      osf_compare: {registration: {id: "h79ws"}, preprint: {id: "kqxy8_v1"},
        link_status: "explicit", publication_minus_registration_days: 17},
    }[params.name];
    return Response.json({jsonrpc: "2.0", id: params.name === "osf_search" ? "wrong" : id,
      result: {isError: false, structuredContent: data, content: [{type: "text", text: JSON.stringify(data)}]}});
  }, {DB});
  assert.deepEqual(requests, names.map(name => ["/mcp/registry", null, "OSF-regression-healthcheck/1.0", name]));
  assert.deepEqual(DB.writes, [[DB.row.checked_at, 0, 0, 0, 1, 0]]);
  assert.equal(DB.history.length, 0, "manual probes cannot replace scheduled verdicts");
  const res = await snapshot(DB);
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), {checked_at: DB.row.checked_at, osf_search: false, osf_fetch: false,
    osf_files: false, osf_contributors: true, osf_compare: false});
});

test("checks endpoint reports unknown for missing, malformed or unavailable snapshots", async () => {
  const DB = database();
  for (const row of [null, {checked_at: "secret"}, {checked_at: new Date().toISOString(), osf_search: "secret"}]) {
    DB.row = row;
    const response = await snapshot(DB);
    assert.equal(response.status, 503);
    assert.deepEqual(await response.json(), unknown);
  }
  const unavailable = await snapshot({prepare() { throw Error("secret"); }});
  assert.equal(unavailable.status, 503);
  assert.deepEqual(await unavailable.json(), unknown);
});

test("a failed snapshot write never blocks the original retention task", async t => {
  const DB = database();
  const prepare = DB.prepare.bind(DB);
  DB.prepare = sql => {
    if (sql.includes("INSERT INTO registry_checks")) throw Error("storage unavailable");
    return prepare(sql);
  };
  t.mock.method(globalThis, "fetch", invalidRecord);
  const tasks = [];
  await app.scheduled(hour(3), {DB}, {waitUntil: task => tasks.push(task)});
  const jobs = await Promise.allSettled(tasks);
  assert.equal(jobs.filter(job => job.status === "rejected").length, 1);
  assert.equal(jobs.find(job => job.status === "rejected").reason.message, "storage unavailable");
  assert.equal(DB.statements.filter(row => row.sql.startsWith("DELETE FROM")).length, 4);
  assert.equal(DB.writes.length, 0);
});

test("hourly checks retain separate failed ticks and run cleanup only at 03:17 UTC", async t => {
  const {default: worker} = await import("./bundle.mjs?multiple-hours");
  const DB = database();
  const fetch = t.mock.method(globalThis, "fetch", invalidRecord);
  for (const h of [2, 3, 4]) {
    const tasks = [];
    await worker.scheduled(hour(h), {DB}, {waitUntil: task => tasks.push(task)});
    await Promise.all(tasks);
    assert.equal(tasks.length, h === 3 ? 2 : 1);
  }
  assert.equal(fetch.mock.callCount(), 15);
  assert.equal(DB.writes.length, 3);
  const errors = DB.statements.filter(row => row.sql.includes("INSERT INTO failure_hourly("));
  assert.equal(errors.length,15);
  assert.ok(errors.every(row => row.params.at(-1) === "verified_qa"));
  assert.deepEqual(DB.history, [2, 3, 4].map(h => [
    Math.floor(hour(h).scheduledTime / 3600000) % 168, new Date(hour(h).scheduledTime).toISOString(), 0, 0, 0, 0, 0,
  ]));
  assert.equal(DB.statements.filter(row => row.sql.startsWith("DELETE FROM")).length, 4);
  assert.equal(DB.statements.filter(row => row.sql.includes("INSERT INTO daily(")).length, 15);
});

test("only expected UTC triggers run checks, with backwards-compatible daily rollout", async t => {
  const {default: worker} = await import("./bundle.mjs?trigger-routing");
  const DB = database();
  const fetch = t.mock.method(globalThis, "fetch", invalidRecord);
  const tasks = [];
  const ctx = {waitUntil: task => tasks.push(task)};
  for (const event of [{}, hour(3, "0 * * * *"), hour(2, "17 3 * * *"),
      {...hour(3), scheduledTime: hour(3).scheduledTime + 60000}]) {
    await worker.scheduled(event, {DB}, ctx);
  }
  assert.equal(tasks.length, 0);
  assert.equal(fetch.mock.callCount(), 0);
  await worker.scheduled(hour(3, "17 3 * * *"), {DB}, ctx);
  await Promise.all(tasks);
  assert.equal(fetch.mock.callCount(), 5);
  assert.equal(DB.history.length, 1);
  assert.equal(DB.statements.filter(row => row.sql.startsWith("DELETE FROM")).length, 4);
});

test("a collection 404 stops the scheduled group and cleanup still completes", async t => {
  const {default: worker} = await import("./bundle.mjs?collection-http");
  const DB = database(), receipts = [], tasks = [];
  const original = DB.prepare.bind(DB);
  DB.prepare = sql => sql.includes("INSERT INTO framework_check_history")
    ? {bind:(...values)=>({run:async()=>receipts.push(values)})} : original(sql);
  const probe = t.mock.method(globalThis,"fetch",async () => new Response(null,{status:404}));
  await worker.scheduled(hour(3), {DB}, {waitUntil:task => tasks.push(task)});
  await Promise.all(tasks);
  assert.equal(probe.mock.callCount(),1);
  assert.equal(DB.history.length,0);
  assert.equal(DB.writes.length,0);
  assert.deepEqual(receipts,[["native-registry-osf_search-unavailable",
    Math.floor(hour(3).scheduledTime / 3600000) % 168, new Date(hour(3).scheduledTime).toISOString(),
    "adapter",200,"content"]]);
  const failures = DB.statements.filter(row=>row.sql.includes("INSERT INTO failure_hourly("));
  assert.equal(failures.length,1);
  assert.ok(failures[0].params.includes("upstream_http"));
  assert.equal(failures[0].params.at(-1),"verified_qa");
  assert.equal(DB.statements.filter(row => row.sql.startsWith("DELETE FROM")).length,4);
});

test("scheduled registry stops on a short upstream throttle without retrying or fabricating a full slot", async t => {
  const DB = database(), receipts = [], tasks = [];
  const original = DB.prepare.bind(DB);
  DB.prepare = sql => sql.includes("INSERT INTO framework_check_history")
    ? {bind:(...values)=>({run:async()=>receipts.push(values)})} : original(sql);
  let requests = 0;
  t.mock.method(globalThis, "fetch", async () => {
    requests++;
    if (requests === 1) return new Response(null,{status:429,headers:{"Retry-After":"1"}});
    return new Response(null,{status:503});
  });
  await app.scheduled(hour(8), {DB}, {waitUntil: task => tasks.push(task)});
  await Promise.all(tasks);
  assert.equal(requests, 1);
  assert.equal(DB.history.length, 0);
  assert.equal(DB.writes.length, 0);
  assert.equal(receipts.length, 1);
  assert.equal(receipts[0][0], "native-registry-osf_search-throttle");
  assert.deepEqual(receipts[0].slice(3), ["adapter",200,"content"]);
  assert.ok(DB.statements.some(row=>row.sql.includes("error_daily") && row.params.includes("tool_rate_limit")));
});

test("a transport 429 halts registry validation and recovery requires a separate run", async () => {
  const DB = database(), receipts = [];
  const original = DB.prepare.bind(DB);
  DB.prepare = sql => sql.includes("INSERT INTO framework_check_history")
    ? {bind:(...values)=>({run:async()=>receipts.push(values)})} : original(sql);
  let calls = 0;
  await runRegistryChecks(async () => {
    calls++;
    return new Response(null,{status:429});
  }, {DB}, hour(9).scheduledTime);
  assert.equal(calls,1);
  assert.deepEqual(receipts[0].slice(3), ["adapter",429,"http"]);
  assert.equal(DB.history.length,0);
  assert.equal(DB.writes.length,0);
  await runRegistryChecks(async () => {
    calls++;
    return new Response(null,{status:500});
  }, {DB}, hour(10).scheduledTime);
  assert.equal(calls,6);
  assert.deepEqual(DB.history[0].slice(2), [0,0,0,0,0]);
});
