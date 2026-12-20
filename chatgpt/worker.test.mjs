import { test } from "node:test";
import assert from "node:assert/strict";
import worker from "./worker.mjs";
import tools from "../tools.json" with { type: "json" };

const endpoint = "https://example.org/mcp";
const json = { "content-type": "application/json" };
const post = (body, headers = json) =>
  worker.fetch(new Request(endpoint, { method: "POST", headers, body }));
async function rpc(method, params = {}) {
  const res = await post(JSON.stringify({ jsonrpc: "2.0", method, id: 123, params }));
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.id, 123);
  return data;
}
const call = (name, args) => rpc("tools/call", { name, arguments: args });
const record = (id = "abc12", attrs = {}) => ({
  id,
  type: "nodes",
  attributes: { title: "Test", public: true, ...attrs },
});
const ref = { kind: "project", identifier: "https://osf.io/abc12/overview/" };
const folder = "170969314e05f9be3b000008";
function fake(t, ...replies) {
  const calls = [];
  t.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({ url, options });
    const value = replies.shift();
    if (!value) throw Error("Unexpected outbound request");
    return value instanceof Response ? value : Response.json(value);
  });
  return calls;
}

test("MCP discovery, initialization and shared tool specs", async () => {
  const info = await rpc("server/discover");
  assert.deepEqual(info.result.supportedVersions, ["2026-07-28"]);
  const init = await rpc("initialize", { protocolVersion: "2025-06-18" });
  assert.equal(init.result.protocolVersion, "2025-06-18");
  const list = (await rpc("tools/list")).result.tools;
  assert.deepEqual(list, tools);
  assert.ok(list.every((t) => t.annotations.readOnlyHint));
  assert.equal((await post('{"jsonrpc":"2.0","method":"notifications/initialized"}')).status, 202);
  assert.equal((await rpc("other")).error.code, -32601);
});

test("only bounded JSON from a permitted origin is accepted", async () => {
  assert.equal((await post("{}", { ...json, Origin: "https://example.com" })).status, 403);
  assert.equal((await post("{}", {})).status, 415);
  assert.equal((await post("x".repeat(65537))).status, 413);
  assert.equal((await post("{")).status, 400);
  assert.equal((await worker.fetch(new Request(endpoint))).status, 405);
  assert.equal((await worker.fetch(new Request("https://example.org/"))).status, 200);
});

test("private keys, arbitrary targets, unexpected inputs and path traversal stay local", async (t) => {
  const calls = fake(t);
  for (const identifier of [
    "https://osf.io/abc12/?view_only=secret",
    "https://bad.example/abc12",
    "../bad",
    "https://user@osf.io/abc12/",
  ]) {
    const result = await call("osf_fetch", { ...ref, identifier });
    assert.equal(result.result.isError, true);
    assert.ok(!JSON.stringify(result).includes("secret"));
  }
  for (const args of [
    { ...ref, token: "value" },
    { ...ref, page: 0 },
    { ...ref, limit: true },
    { ...ref, folder_id: "../escape" },
  ]) {
    assert.equal((await call("osf_files", args)).error.code, -32602);
  }
  assert.equal((await call("osf_delete", ref)).error.code, -32602);
  assert.equal(calls.length, 0);
});

test("typed record URLs and registration DOIs resolve to public API paths", async (t) => {
  const base = "https://api.osf.io/v2/";
  const cases = [
    ["project", base + "nodes/abc12/", "nodes", "abc12"],
    ["registration", base + "registrations/PG3NY", "registrations", "pg3ny"],
    ["preprint", base + "preprints/paper_v1/", "preprints", "paper_v1"],
    ["registration", "10.17605/OSF.IO/PG3NY", "registrations", "pg3ny"],
    ["registration", "https://doi.org/10.17605/osf.io/pg3ny/", "registrations", "pg3ny"],
  ];
  const calls = fake(t, ...cases.map(([, , type, id]) => ({ data: { ...record(id), type } })));
  for (const [kind, identifier, , id] of cases) {
    const { result } = await call("osf_fetch", { kind, identifier });
    assert.equal(result.isError, false);
    assert.equal(result.structuredContent.id, id);
  }
  assert.deepEqual(calls.map((c) => c.url), cases.map(([, , type, id]) => base + type + "/" + id + "/"));
});

test("wrong record kinds and noncanonical API links or DOIs stay local", async (t) => {
  const calls = fake(t);
  const link = "https://api.osf.io/v2/nodes/abc12/";
  const doi = "10.17605/OSF.IO/abc12";
  for (const [kind, identifier] of [
    ["registration", link], ["project", doi], ["preprint", doi],
    ["project", link + "?view_only=secret"], ["project", link + "#secret"],
    ["project", link.replace("api.", "user@api.")],
    ["project", link.replace("osf.io", "osf.io.example")],
    ["registration", doi + "_v1"], ["registration", doi + "?token=secret"],
    ["registration", doi.replace("17605", "31234")],
  ]) {
    const { result } = await call("osf_fetch", { kind, identifier });
    assert.equal(result.isError, true);
    assert.ok(!JSON.stringify(result).includes("secret"));
  }
  assert.equal(calls.length, 0);
});

test("title search encodes special characters and never follows links.next", async (t) => {
  const calls = fake(t, {
    data: [record(), record("def34", { public: false })],
    links: { next: "https://bad.example", meta: { total: 9 } },
  });
  const { result } = await call("osf_search", {
    kind: "project",
    query: "café & coast",
    limit: 2,
    page: 2,
  });
  assert.equal(result.isError, false);
  const data = result.structuredContent;
  assert.deepEqual(JSON.parse(result.content[0].text), data);
  assert.equal(data.results.length, 1);
  assert.deepEqual([data.next_page, data.total, data.omitted], [3, 9, 1]);
  assert.equal(calls.length, 1);
  const url = new URL(calls[0].url);
  assert.equal(url.origin + url.pathname, "https://api.osf.io/v2/nodes/");
  assert.equal(url.searchParams.get("filter[title][icontains]"), "café & coast");
  assert.equal(url.searchParams.get("page[size]"), "2");
  assert.equal(url.searchParams.get("page"), "2");
  assert.equal(calls[0].options.redirect, "manual");
  assert.equal(calls[0].options.headers.Authorization, undefined);
});

test("public registration answers are bounded and omit attachments", async (t) => {
  const registration = {
    ...record("abc12", {
      registration_responses: { method: "x".repeat(3000), file: { private: "secret" } },
    }),
    type: "registrations",
  };
  fake(t, { data: registration });
  const { result } = await call("osf_fetch", { kind: "registration", identifier: "abc12" });
  assert.equal(result.structuredContent.registration_responses.method.length, 2000);
  assert.equal(result.structuredContent.truncated, true);
  assert.ok(!JSON.stringify(result).includes("secret"));
});

test("withdrawal, private records, redirects and service failures stop lookups", async (t) => {
  const failures = [
    { data: record("abc12", { withdrawn: true }) },
    { data: record("abc12", { embargoed: true }) },
    { data: record("other") },
    new Response("secret", { status: 302 }),
    new Response("secret", { status: 429 }),
  ];
  const calls = fake(t, ...failures);
  for (const _ of failures) {
    const reply = await call("osf_contributors", ref);
    assert.equal(reply.result.isError, true);
    assert.ok(!JSON.stringify(reply).includes("secret"));
  }
  assert.equal(calls.length, failures.length);
});

test("file listing uses the resolved preprint version and safe links", async (t) => {
  const preprint = { ...record("abc12_v2"), type: "preprints" };
  const file = {
    type: "files",
    id: folder,
    attributes: { name: "data.csv", size: 4, kind: "file", provider: "osfstorage" },
    links: { html: "https://bad.example", download: "https://bad.example" },
  };
  const calls = fake(t, { data: preprint }, { data: [file] });
  const { result } = await call("osf_files", {
    kind: "preprint",
    identifier: "https://osf.io/preprints/psyarxiv/abc12/",
    folder_id: folder,
  });
  assert.equal(result.structuredContent.id, "abc12_v2");
  assert.equal(
    calls[1].url.split("?")[0],
    "https://api.osf.io/v2/preprints/abc12_v2/files/osfstorage/" + folder + "/",
  );
  assert.ok(!JSON.stringify(result).includes("bad.example"));
});

test("private title searches stay local and do not echo the input", async (t) => {
  const calls = fake(t, { data: [] });
  for (const query of [
    "https://osf.io/abc12/?view_only=synthetic", "view_only=synthetic", "Bearer synthetic",
    "Authorization: Basic synthetic", "client_secret=synthetic", "private API-Key: synthetic",
    "PASSWORD = synthetic", "X-Amz-Signature=synthetic", "contact synthetic@example.org",
    "id_token:synthetic", "refresh-token=synthetic",
  ]) {
    const { result } = await call("osf_search", { kind: "project", query });
    assert.equal(result.isError, true);
    assert.doesNotMatch(JSON.stringify(result), /synthetic/);
  }
  assert.equal(calls.length, 0);
  const { result } = await call("osf_search", { kind: "project", query: "password security & token pricing" });
  assert.equal(result.isError, false);
  assert.equal(calls.length, 1);
});

test("public metadata omits private links and preserves safe anchors on recovery", async (t) => {
  const safe = "https://doi.org/10.1234/test";
  const preprint = (attrs, doi) => ({
    data: { ...record("paper_v1", attrs), type: "preprints", links: { preprint_doi: doi } },
  });
  fake(t, preprint({
    data_links: [safe + "#key=synthetic", safe + "#access_token%3Dsynthetic", safe + "#methods"],
    prereg_links: [safe + "?refresh_token=synthetic", safe + "?client_secret=synthetic",
      safe + "?apiKey=synthetic", safe + "?api-key=synthetic", safe + "?X-Amz-Signature=synthetic",
      safe + "?SIG=synthetic", safe + "?x-goog-%73ignature=synthetic", safe + "?password=synthetic"],
  }, safe + "?%69d_token=synthetic"), preprint({ prereg_links: [safe] }, safe));
  const args = { kind: "preprint", identifier: "paper_v1" };
  const { result } = await call("osf_fetch", args);
  assert.doesNotMatch(JSON.stringify(result), /synthetic/);
  assert.deepEqual(result.structuredContent.data_links, [safe + "#methods"]);
  assert.deepEqual(result.structuredContent.prereg_links, []);
  assert.equal(result.structuredContent.preprint_doi, undefined);
  assert.equal(result.structuredContent.truncated, true);
  const fixed = (await call("osf_fetch", args)).result.structuredContent;
  assert.equal(fixed.id, "paper_v1");
  assert.equal(fixed.preprint_doi, safe);
  assert.deepEqual(fixed.prereg_links, [safe]);
});

test("contributor identity conflicts are omitted until corrected", async (t) => {
  const user = { type: "users", id: "def34", attributes: { full_name: "A. Example" } };
  const row = (id) => ({
    type: "contributors",
    attributes: { bibliographic: true },
    embeds: { users: { data: user } },
    relationships: { users: { data: { type: "users", id } } },
  });
  fake(t, { data: record() }, { data: [row("xyz99"), row({}), row("DEF34")] });
  const { result } = await call("osf_contributors", ref);
  assert.equal(result.structuredContent.omitted, 2);
  assert.deepEqual(result.structuredContent.results, [
    { id: "def34", name: "A. Example", bibliographic: true, url: "https://osf.io/def34/" },
  ]);
});

test("contributors expose names and citation credit without private fields", async (t) => {
  const user = { id: "j4567", attributes: { full_name: "Casey Q", email: "private@example.org" } };
  const calls = fake(
    t,
    { data: record() },
    {
      data: [
        {
          type: "contributors",
          attributes: { bibliographic: true, permission: "admin" },
          embeds: { users: { data: user } },
        },
      ],
    },
  );
  const { result } = await call("osf_contributors", ref);
  assert.deepEqual(result.structuredContent.results, [
    { id: "j4567", name: "Casey Q", bibliographic: true, url: "https://osf.io/j4567/" },
  ]);
  assert.ok(calls[1].url.includes("embed=users"));
});

test("search preserves top-level totals, including zero, with legacy fallback", async (t) => {
  fake(t, ...[214, 0, -1, "1"].map(total => ({
    data: [], meta: { total }, links: { meta: { total: 7 } },
  })));
  for (const expected of [214, 0, 7, 7]) {
    const { result } = await call("osf_search", {kind: "project", query: "coast"});
    assert.equal(result.structuredContent.total, expected);
  }
});

test("registration answer keys count against the budget and sensitive fragments are omitted", async (t) => {
  const registration_responses = Object.fromEntries(Array.from({length: 8}, (_, i) =>
    [String(i).repeat(128), "x".repeat(2000)]));
  const data_links = ["https://example.org/#access_token=secret", "https://example.org/#methods"];
  fake(t, {data: {...record("abc12", { registration_responses, data_links }), type: "registrations"}});
  const { result } = await call("osf_fetch", {kind: "registration", identifier: "abc12"});
  const data = result.structuredContent;
  assert.deepEqual(data.data_links, [data_links[1]]);
  assert.equal(Object.entries(data.registration_responses).reduce((n,[k,v]) => n+k.length+v.length,0), 16000);
  assert.equal(data.truncated, true);
});

test("all four advertised examples reach their own public tool", async t => {
  const { tools: list } = (await rpc("tools/list")).result;
  const project = record("4827u", { title: "Reproducibility" });
  const replies = {
    osf_search: [{ data: [project] }],
    osf_fetch: [{ data: project }],
    osf_files: [{ data: project }, { data: [] }],
    osf_contributors: [{ data: project }, { data: [] }],
  };
  assert.deepEqual(list.map(tool => tool.name).sort(), Object.keys(replies).sort());
  const calls = fake(t, ...list.flatMap(tool => replies[tool.name]));
  for (const tool of list) {
    const args = JSON.parse(tool.description.split("Example arguments ")[1]);
    const { result } = await call(tool.name, args);
    assert.equal(result.isError, false);
    const data = result.structuredContent;
    if (tool.name === "osf_search") assert.equal(data.results[0].lookup.identifier, project.id);
    else assert.equal(data.id, project.id);
  }
  assert.equal(calls.length, 6);
});

test("search preserves usable hits and reports malformed public responses", async t => {
  const bad = [record("../bad"), { ...record(), type: "preprints" }];
  const calls = fake(t, { data: bad }, { data: [...bad, record()], links: { next: "ignored" } },
    { data: record() }, { data: record() }, { data: [] }, { data: record() }, { data: [] });
  const args = { kind: "project", query: "Test" };
  assert.equal((await call("osf_search", args)).result.isError, true);
  const page = (await call("osf_search", args)).result.structuredContent;
  assert.deepEqual([page.results.length, page.omitted, page.next_page], [1, 2, 2]);
  const { lookup } = page.results[0];
  assert.deepEqual(lookup, { kind: "project", identifier: "abc12" });
  for (const name of ["osf_fetch", "osf_files", "osf_contributors"]) {
    const { result } = await call(name, lookup);
    assert.equal(result.isError, false);
    assert.equal(result.structuredContent.id, "abc12");
  }
  assert.equal(calls.length, 7);
});

test("search links and lookup arguments preserve the exact public ID and version", async t => {
  const cases = [
    ["project", "nodes", "abc12", "https://osf.io/other/"],
    ["registration", "registrations", "abc12", "https://osf.io/abc12/?share=secret"],
    ["preprint", "preprints", "ppr12_v2", "https://osf.io/preprints/osf/ppr12/"],
    ["preprint", "preprints", "ppr12_v2", "https://osf.io/preprints/osf/ppr12_v2/"],
  ];
  const calls = fake(t, ...cases.flatMap(([, type, id, html]) => {
    const row = { ...record(id), type, links: { html } };
    return [{ data: [row] }, { data: row }, { data: row }];
  }));
  for (const [kind, , id, html] of cases) {
    const hit = (await call("osf_search", { kind, query: "Test" })).result.structuredContent.results[0];
    assert.equal(hit.url, html.endsWith("ppr12_v2/") ? html : "https://osf.io/" + id + "/");
    assert.deepEqual(hit.lookup, { kind, identifier: id });
    for (const args of [hit.lookup, { kind, identifier: hit.url }]) {
      const { result } = await call("osf_fetch", args);
      assert.equal(result.structuredContent.id, id);
      assert.equal(result.structuredContent.url, hit.url);
      assert.equal(calls.at(-1).url, hit.api_url);
    }
  }
  assert.equal(calls.length, cases.length * 3);
});
