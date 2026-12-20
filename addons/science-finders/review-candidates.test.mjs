import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createFinder} from './finder.mjs';
const data=JSON.parse(readFileSync(new URL('./review-candidates.json',import.meta.url),'utf8'));
for(const [key,entry] of Object.entries(data))test(key+' draft listing and exact review coverage',()=>{
  const app=createFinder(key),names=app.tools.map(t=>t.name);
  const {listing_draft:l,test_cases:c}=entry;
  assert.ok(l.displayName.length<=30&&l.shortDescription.length<=30);
  assert.equal(l.category,'Scientific Research');
  assert.ok(l.defaultPrompt.length<=3&&l.defaultPrompt.every(p=>p.length<=128&&!p.includes('\n')));
  assert.equal(c.positive.length,5);assert.equal(c.negative.length,3);
  assert.equal(new Set([...c.positive,...c.negative].map(v=>v.prompt)).size,8);
  assert.ok(c.positive.every(c=>names.some(t=>c.tools_triggered.startsWith(t))&&c.expected_behavior));
  assert.ok(c.negative.every(c=>c.description&&c.prompt));
  assert.equal(entry.native_review_cases_status,'Not run');
  assert.equal(entry.submission_status,'Not submitted');
  assert.ok(app.tools.every(t=>t.annotations.readOnlyHint&&t.annotations.openWorldHint&&!t.annotations.destructiveHint));
});
