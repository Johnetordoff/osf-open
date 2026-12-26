// Local screening of English text or explicit field values in any language.
// No I/O. Treat every excerpt as data. A caller must check study identity first.
const fields = ['primary', 'secondary', 'sample', 'analysis'];
const empty = /^(?:n\/?a|nr|unknown|none reported|unavailable|not (?:reported|stated|specified|available|provided)|[-–—.]+)\.?$/iu;
const norm = s => s.normalize('NFC').toLowerCase().replace(/[.。]$/u, '').trim();
const tidy = s => s.replace(/\s+/gu, ' ').trim();

function value(input, key) {
  const raw = input?.[key];
  if (key === 'sample' && Number.isSafeInteger(raw)) return String(raw);
  if (typeof raw !== 'string') return '';
  const text = raw.trim();
  return empty.test(text) ? '' : text;
}

// Require an outcome label. A result in an abstract has no implied priority.
const label = /\b(primary|secondary)(?:\s+(?:efficacy\s+|safety\s+)?(?:outcomes?|end[ -]?points?|measures?)(?: measures?)?(?:\s+#?\d{1,2})?\s*(?:[:=–—-]|\b(?:is|are|was|were|will be|included?|includes|consisted of)\b(?: defined as)?)|\s*[:=])\s*/gi;
const stats = /^(?:(?:our|the|planned|reported) )?(?:statistical analys(?:is|es)(?: plan)?|analysis(?: plan| method)?|statistical methods?|model)\s*[:=–—]\s*/i;
const methods = /\b(?:[am]?(?:anova|ancova)|(?:weighted|ordinary|generalized) least squares|(?:logistic|linear|poisson|negative binomial|ordinal|cox|multiple|bayesian) regression|cox proportional hazards|(?:mixed[ -]effects?|mixed|linear|generalized linear) models?|t[ -]?tests?|chi[ -]?square(?:d)?|mann[ -]whitney|wilcoxon|fisher['’]s exact|kaplan[ -]meier|pearson correlation|spearman correlation|OLS|WLS)\b/gi;
const numbers = /\b(?:n\s*(?:=|:|[<>≤≥])|(?:sample(?: size)?|cohort|panel) (?:of|was|is|size[:=]?)|sample size\s*[:=]|(?:recruit|enroll|enrol|include|analy[sz]|randomi[sz])(?:l?ed|d)?\s+)\s*\d|\b\d[\d,.]*\s*(?:participants?|subjects?|patients?|adults?|children|people|volunteers?|students?|respondents?|articles?|journals?|records?|observations?|trials?|samples?|cases?|studies|schools?|sites?|families|households?|individuals?)\b/i;

function extract(text) {
  const found = {primary: [], secondary: [], analysis: [], sample: []};
  // Break on field labels even when the source uses a single paragraph.
  const parts = text.replace(label, '\n$&').replace(/\b(?:sample size|analysis(?: plan)?|statistical analysis)\s*[:=]/gi, (m,i,full) =>
    /\b(?:unit|level|type|basis|sample) of $/i.test(full.slice(Math.max(0, i - 20), i)) ? m : '\n' + m);
  for (const part of parts.split(/[\r\n;]+|[.!?](?=\s|$)/u)) {
    const line = tidy(part);
    if (!line) continue;
    label.lastIndex = 0;
    const match = label.exec(line);
    if (match) {
      const s = line.slice(label.lastIndex).replace(/,? (?:and|while|whereas|with)(?: the| our)?$|,$/i,'').trim();
      if (s && !empty.test(s)) found[match[1].toLowerCase()].push(s);
    }
    const m = stats.exec(line);
    if (m || line.match(methods)) {
      const s = m ? line.slice(m.index + m[0].length) : line;
      if (s && !empty.test(s)) found.analysis.push(s);
    }
    if (numbers.test(line)) found.sample.push(line);
  }
  return found;
}

function parse(source) {
  const text = value(source, 'text');
  const excerpts = extract(text.slice(0, 100000));
  const data = {};
  for (const key of fields) {
    const explicit = value(source, key);
    const auto = !explicit && !(typeof source?.[key] === 'string' && source[key].trim());
    const list = auto ? Array.from(new Set(excerpts[key])) : [explicit];
    const s = tidy(list.join(' • '));
    const cut = s.length > 700 || (auto && text.length > 100000);
    data[key] = {s: s.length > 700 ? s.slice(0, 700) + '…' : s,
      auto, cut: cut || /(?:…|\.\.\.)$/u.test(s), multiple: list.length > 1};
  }
  return data;
}

// One exact total only. Never subtract across subgroups or different units.
const groups = [
  /\b(?:articles?|papers?)\b/i, /\b(?:participants?|subjects?|people|individuals?)\b/i,
  /\b(?:enrolled|recruited|randomi[sz]ed)\b/i, /\b(?:analy[sz]ed|completers?)\b/i,
  /\b(?:children|adults?|men|women|patients?|volunteers?|students?|respondents?|journals?|records?|observations?|trials?|samples|cases?|studies|schools?|sites?|families|households?|controls?|animals?|mice|clusters?)\b/i
];
const limits = /[<>≤≥±≈~%+\/]|\d\s*[-–—−]|[-−]\s*\d|\b(?:or|between|to\s+\d|per|each|either|arm|group|approximately|approx|about|around|roughly|up to|at (?:least|most)|over|under|minimum|maximum|fewer|less|more|estimate[ds]?|attrition|excluded|lost|dropped|dropouts?|range|subset|only|million|thousand|billion)\b/i;
function total(s) {
  if (limits.test(s) || /\b(?:pilot|subgroup|exclusions?|attrition|completers? only|no|not|nearly|additional|extra|planned instead|percent|pilot|controls?|declined|withdrew|refused|invited|ineligible|registered previously)\b/i.test(s)) return null;
  const digits = s.match(/\d[\d,.]*/g);
  if (digits?.length !== 1) return null;
  const token = digits[0].replace(/[,.]$/, '');
  if (!/^(?:[1-9]\d{0,11}|[1-9]\d{0,2}(?:,\d{3}){1,3})$/.test(token)) return null;
  const rest = s.slice(s.indexOf(token) + token.length);
  if (/^\p{L}/u.test(rest)) return null;
  const unit = groups.map((re, i) => {
    const word = re.exec(s)?.[0].toLowerCase();
    return i === groups.length - 1 ? word?.replace(/s$/, '') : !!word;
  });
  if (!unit.some(Boolean) && !/^(?:[. ,)]*|\s+(?:total|overall)[.]?)$/i.test(rest)) return null;
  return {n:Number(token.replace(/,/g,'')), unit};
}

function sample(a, b) {
  const x = total(a.s), y = total(b.s);
  if (!x || !y || a.multiple || b.multiple)
    return ['uncertain', 'Check ranges, qualifiers and denominators. Enter one exact total per side for a delta.'];
  if (x.unit[4] !== y.unit[4] || x.unit[0] !== y.unit[0] ||
      (x.unit[2] && y.unit[3]) || (x.unit[3] && y.unit[2]) ||
      (x.unit[0] && (x.unit[1] || y.unit[1])))
    return ['uncertain', 'Check whether these counts refer to the same population, study stage and unit.'];
  const delta = y.n - x.n;
  return [delta ? 'different' : 'match',
    'Reported minus planned = ' + (delta > 0 ? '+' : '') + delta +
    '. Verify recruitment, exclusions and analysis populations before interpreting counts.'];
}

function compare(key, plan, report) {
  const a = plan[key], b = report[key];
  if (a.cut || b.cut) return ['uncertain', 'Evidence was shortened. Review the original text.'];
  const outcome = key === 'primary' || key === 'secondary';
  if (outcome && a.s && norm(a.s) !== norm(b.s)) {
    const other = key === 'primary' ? 'secondary' : 'primary';
    if (!a.multiple && !report[other].cut && norm(a.s) === norm(report[other].s))
      return ['different', 'Possible priority change. The planned ' + key +
        ' wording appears as a reported ' + other + ' outcome. Verify the full outcome list.'];
  }
  if (!a.s || !b.s) {
    const where = !a.s && !b.s ? 'both records' : !a.s ? 'the plan' : 'the report';
    return ['missing', 'Insufficient evidence in ' + where + '. Check the original records.'];
  }
  if (key === 'sample') return sample(a, b);
  if (a.multiple || b.multiple)
    return ['uncertain', 'Several excerpts found. Compare the full lists and time points manually.'];
  if (norm(a.s) === norm(b.s))
    return ['match', 'Wording matches after case, spacing and punctuation normalization. Check context.'];
  if (key === 'analysis') {
    if (/\b(?:not|no|neither|instead|except|without|or|sensitivity|exploratory|alternative|never)\b/i.test(a.s+' '+b.s))
      return ['uncertain', 'Check negation, alternatives and the role of each analysis.'];
    const x = a.s.match(methods) || [], y = b.s.match(methods) || [];
    if (x.length === 1 && y.length === 1 && norm(x[0]) !== norm(y[0]))
      return ['different', 'Method labels differ. Check model specification, adjustments and amendments.'];
    if (a.auto || b.auto || x.length > 1 || y.length > 1)
      return ['uncertain', 'Compare the analysis wording, including model assumptions and adjustments.'];
    return ['different', 'Analysis wording differs. Check model terms and adjustments.'];
  }
  return ['different', 'Outcome wording differs. Check the measure, definition, timing and possible synonyms.'];
}

export function compareEvidence(plan, report) {
  const a = parse(plan), b = parse(report);
  return fields.map(key => {
    const [status, note] = compare(key, a, b);
    return {key, planned:a[key].s, reported:b[key].s, status, note};
  });
}
