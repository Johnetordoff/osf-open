import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";

const source = readFileSync(new URL("./catalog-search.js", import.meta.url), "utf8");
test("catalog works independently of the accordion, including no matches and recovery", () => {
  const field = {value: "  pEKiNg ", addEventListener(e, cb) { this[e] = cb; }};
  const count = {textContent: "2 catalog entries"};
  const cards = ["Peking University", "OSF Projects · Harvard Dataverse"].map(textContent =>
    ({textContent, open: true}));
  const document = {
    getElementById: id => ({find:field, count})[id],
    querySelectorAll: selector => selector === "details.catalog-entry" ? cards : []
  };
  runInNewContext(source, {document});
  assert.deepEqual(cards.map(c => c.hidden), [false, true]);
  assert.equal(cards[1].open, false);
  assert.equal(count.textContent, "1 matching catalog entry");
  field.value = "Harvard"; field.input();
  assert.deepEqual(cards.map(c => c.hidden), [true, false]);
  field.value = "no such entry"; field.input();
  assert.equal(count.textContent, "0 matching catalog entries");
  field.value = ""; field.input();
  assert.equal(count.textContent, "2 catalog entries");
  assert.ok(cards.every(c => !c.hidden && !c.open));
});
