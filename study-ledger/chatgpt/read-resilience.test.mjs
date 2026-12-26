import {test} from "node:test";
import assert from "node:assert/strict";
import {execute, OSFError} from "./osf.mjs";

const target = {kind:"project", identifier:"abc12"};
const fetchRecord = () => execute("osf_fetch", target, false);
const rejected = (reason, message = /./) => error => {
  assert.ok(error instanceof OSFError);
  assert.equal(error.reason, reason);
  assert.match(error.message, message);
  assert.doesNotMatch(error.message, /private-fixture|abc12/);
  return true;
};

test("collection URLs never become record IDs, while exact preprint links still work", async t => {
  const send = t.mock.method(globalThis, "fetch", async () => Response.json({
    data:{id:"paper_v2", type:"preprints", attributes:{public:true}}
  }));
  for (const kind of ["project", "preprint", "registration"]) {
    for (const path of ["preprints/", "registries", "registrations/"]) {
      await assert.rejects(execute("osf_fetch", {kind, identifier:"https://osf.io/" + path}),
        rejected("invalid_identifier", /osf_search.*lookup/));
    }
  }
  assert.equal(send.mock.callCount(), 0);
  const result = await execute("osf_fetch", {kind:"preprint", identifier:"https://osf.io/preprints/osf/paper_v2/"});
  assert.equal(result.id, "paper_v2");
  assert.equal(send.mock.calls[0].arguments[0], "https://api.osf.io/v2/preprints/paper_v2/");
});

test("discard failed responses once, without following redirects or losing the reason", async t => {
  let status, cancelled = 0;
  const send = t.mock.method(globalThis, "fetch", async () => new Response(new ReadableStream({
    cancel() { cancelled++; throw Error("private-fixture"); }
  }), {status, headers:{location:"https://private-fixture.example/"}}));
  for (status of [401,403,404,410])
    await assert.rejects(fetchRecord(), rejected("record_unavailable", /private.*Do not repeat.*osf_search.*lookup/));
  for (status of [302,500,502,503])
    await assert.rejects(fetchRecord(), rejected("upstream_http"));
  status = 429;
  await assert.rejects(fetchRecord(), rejected("tool_rate_limit"));
  status = 404;
  await assert.rejects(execute("osf_search", {kind:"project", query:"test"}), rejected("upstream_http"));
  assert.equal(send.mock.callCount(), 10);
  assert.equal(cancelled, 10);
  for (const {arguments:[url, options]} of send.mock.calls) {
    assert.equal(new URL(url).origin, "https://api.osf.io");
    assert.equal(options.redirect, "manual");
  }
});

test("malformed provider payloads and failed network transfers have distinct diagnostics", async t => {
  const replies = [
    () => new Response('{"private-fixture":'),
    () => new Response(Uint8Array.of(0xff)),
    () => new Response(Uint8Array.of(0xe2, 0x82)),
    () => new Response(new ReadableStream({start(c){c.error(new Error("private-fixture"));}})),
    () => { throw new TypeError("private-fixture"); },
    () => { throw new DOMException("private-fixture", "TimeoutError"); }
  ];
  const send = t.mock.method(globalThis, "fetch", async () => replies.shift()());
  for (let i=0; i<3; i++) await assert.rejects(fetchRecord(), rejected("invalid_response"));
  for (let i=0; i<3; i++) await assert.rejects(fetchRecord(), rejected("upstream_network"));
  assert.equal(send.mock.callCount(), 6);
});

test("unavailable root and missing folder guidance are distinct, with no automatic fallback", async t => {
  const send = t.mock.method(globalThis, "fetch", async url => url.includes("/files/")
    ? new Response("private-fixture", {status:403})
    : Response.json({data:{id:target.identifier, type:"nodes", attributes:{public:true}}}));
  await assert.rejects(execute("osf_files", target), rejected("record_unavailable", /No public root/));
  await assert.rejects(execute("osf_files", {...target, folder_id:"a".repeat(24)}),
    rejected("record_unavailable", /Omit folder_id/));
  assert.equal(send.mock.callCount(), 4);
});
