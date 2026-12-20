import test from 'node:test';
import assert from 'node:assert/strict';
import { compareEvidence as compare } from './engine.mjs';

const statuses = (...args) => compare(...args).map(x => x.status);
const counts = (a,b) => compare({sample:a}, {sample:b})[2];
const cases = [
  {text:'Primary outcome: Focus at 3 months. Secondary outcome: Retention. Sample size: 120 participants. Analysis plan: Linear regression.'},
  {text:'The primary endpoint was retention, while the secondary measure was focus at 3 months. We enrolled 115 participants and used logistic regression.'}
];

test('returns a stable, string-only four-field comparison with missing evidence', () => {
  const missing = compare();
  assert.deepEqual(missing.map(x => x.key), ['primary','secondary','sample','analysis']);
  for (const row of missing) {
    assert.deepEqual(Object.keys(row), ['key','planned','reported','status','note']);
    assert.equal(row.status,'missing');
    assert.ok(Object.values(row).every(v => typeof v === 'string'));
  }
});

test('detects priority swaps, sample loss and model changes in prose', () => {
  const rows = compare(...cases);
  assert.deepEqual(rows.map(x => x.status), Array(4).fill('different'));
  assert.match(rows[0].note, /reported secondary/);
  assert.match(rows[1].note, /reported primary/);
  assert.equal(rows[1].reported,'focus at 3 months');
  assert.match(rows[2].note, /-5\./);
  assert.match(rows[3].note, /Method labels differ/);
});

test('distinguishes primary time points and normalized secondary wording', () => {
  const plan = {primary:'Reading at 3 weeks',secondary:'Recall.  '};
  const paper = {primary:'Reading at 6 weeks',secondary:'  RECALL'};
  assert.deepEqual(statuses(plan,paper).slice(0,2), ['different','match']);
});

test('reports the sign of deltas and respects English thousands separators', () => {
  assert.equal(counts('N=1,000','1000 participants').status,'match');
  assert.match(counts(90, 'N=105').note,/\+15\./);
  assert.match(counts('250 participants',200).note,/-50\./);
});

test('does not infer an exact count for ranges, arms, percentages, or multiple counts', () => {
  for (const s of ['120–140','80 per arm','~100','about 140','at least 25','N>30',
    '24.5','0','10%','N = 100 or 110','100 participants, 5 excluded','80-100',
    '80 to 100', 'N = 1.5 million', 'N=50 pilot subjects','25 controls','100 participants each',
    'N = 80\nN = 90','N = 100 at 3 months','12 dogs','N=1e4','-8','N = 55 + 30'])
    assert.equal(counts(s,110).status,'uncertain',s);
});

test('does not subtract noncomparable populations or enrollment and analysis counts', () => {
  for (const pair of [['200 people','180 articles'], ['100 adults','100 children'],
    ['recruited 200 participants','analyzed 192 participants'],['200 patients','190 records']])
    assert.equal(counts(...pair).status,'uncertain');
});

test('keeps explicit values ahead of auto-detection and supports Unicode values', () => {
  const a = {primary:'Διάρκεια',sample:'105',text:'Primary outcome: autre. N = 100. Secondary: الأثر.'};
  const b = {primary:'διάρκεια',sample:'105',secondary:'الأثر'};
  assert.deepEqual(statuses(a,b),['match','match','match','missing']);
});

test('preserves uncertainty when methods are negated, conditional or multiply described', () => {
  const a = {analysis:'Linear regression'};
  for (const text of ['We did not use logistic regression.', 'We used ANOVA or a t-test.',
    'We used logistic regression. Other analyses used ANCOVA.','A sensitivity analysis used a t-test.'])
    assert.equal(compare(a,{text})[3].status,'uncertain');
  assert.equal(compare(a,{text:'We ran linear regression with covariates.'})[3].status,'uncertain');
});

test('retains uncertainty for repeated outcomes and clipped evidence', () => {
  assert.equal(compare({text:'Primary: Sleep. Primary: Duration.'},{primary:'Sleep'})[0].status,'uncertain');
  const s = 'word '.repeat(500);
  const result = compare({primary:s},{primary:s})[0];
  assert.equal(result.status,'uncertain');
  assert.ok(result.reported.length <= 701);
  assert.equal(compare({text:'Primary: Noise.'+' '.repeat(100001)},{primary:'Noise'})[0].status,'match');
  assert.equal(compare({text:'Primary: Noise.'+'x'.repeat(100001)},{primary:'Noise'})[0].status,'uncertain');
});

test('missing labels and absent evidence stay missing', () => {
  const a = {primary:'Scores',secondary:'Success',sample:'120',analysis:'ANOVA'};
  const b = {text:'Scores improved markedly. Unit of analysis: one observation.', sample:'NR'};
  assert.deepEqual(statuses(a,b), ['missing','missing','missing','missing']);
  assert.equal(compare({text:'Primary outcome: Not available.'},{primary:'Scores'})[0].status,'missing');
});

test('works with blank form fields and suppresses untrusted non-strings', () => {
  const a = {primary:'   ',text:'Primary outcome: Speed. Secondary: Recall.'};
  const b = {primary:'Speed', secondary:{x:'Recall'}};
  assert.deepEqual(statuses(a,b).slice(0,2), ['match','missing']);
});
