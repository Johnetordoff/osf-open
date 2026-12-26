// Export a bounded projection, never the case input, full manuscript or API body.
const reportScope = "Screening compares cited excerpts and identifiers. Check the original methods, amendments and outcomes. Posting dates cannot establish when data collection began. A match does not establish adherence. A difference does not establish misconduct.";
const reportPrivacy = "This file can contain private excerpts. Review and redact it before sharing.";
const reportFields = {primary:"Primary outcomes", secondary:"Secondary outcomes", sample:"Sample size", analysis:"Statistical analysis"};
const reportStates = {reviewed:"Screened",blocked:"Review blocked",error:"Review failed",
  different:"Difference to review",uncertain:"Check manually",missing:"Insufficient evidence",match:"Match"};
const exportText = value => {
  const s = typeof value === "string" || Number.isFinite(value) ? String(value) : "";
  if (/\b(?:bearer\s+\S|(?:view[_-]?only|(?:access|refresh|id)[_-]?token|password|client_secret|api[_-]?key|x-amz-signature|authorization)\s*[:=])/i.test(s)) return "[Sensitive value omitted]";
  return s.replace(/[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]/g,"");
};
function exportLink(s) {
  if (typeof s !== "string" || /[\s?#]|\/\.{1,2}(?:\/|$)/.test(s)) return "";
  return /^https:\/\/(?:osf\.io\/(?:(?:preprints|registries)\/[a-z0-9_-]+\/|registrations\/)?[a-z0-9]{5,12}(?:_v[1-9]\d{0,5})?\/?|zenodo\.org\/records\/[1-9]\d{0,14}|api\.figshare\.com\/v2\/articles\/[1-9]\d{0,14}(?:\/versions\/[1-9]\d{0,5})?|doi\.org\/10\.\d{4,9}\/[a-z0-9._;()+\/-]{1,210})$/i.test(s) && !s.slice(8).includes("//") ? s : "";
}
function exportData(results) {
  const pick = (o,keys) => Object.fromEntries(keys.split(" ").filter(k=>o[k]!=null).map(k=>[k,exportText(o[k])]));
  const source = r => r ? {...pick(r,"title id kind version source doi preprint_doi article_doi date_registered date_published"),
    url:exportLink(r.url), truncated:!!r.truncated, withdrawn:!!r.withdrawn,
    ...(Array.isArray(r.related) ? {related:r.related.map(exportText)} : {})} : null;
  const pair = p => p ? {...pick(p,"link_status chronology_status"),registration:source(p.registration),preprint:source(p.preprint),
    publication_minus_registration_days:p.link_status==="explicit" && Number.isSafeInteger(p.publication_minus_registration_days) ?
      p.publication_minus_registration_days : null, evidence_gaps:(p.evidence_gaps||[]).map(exportText)} : null;
  return {schema:"study-ledger/review/1", version:"0.3.2",generatedAt:new Date().toISOString(),
    scope:reportScope,privacy:reportPrivacy,results:results.map(r=>({
      ...pick(r,"label status note"),pair:pair(r.pair),
      comparisons:(r.comparisons||[]).map(c=>pick(c,"key planned reported status note planSource reportSource")),
      finders:(r.finders||[]).map(f=>({...pick(f,"ref status note"),record:source(f.record)}))
    }))};
}

export function reportJSON(results) {
  return JSON.stringify(exportData(results),null,2);
}

export function reportHTML(results, owl="") {
  const data = exportData(results);
  const esc = s => String(s ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
  const b = s => '<bdi dir="auto">'+esc(s)+'</bdi>';
  const state = s => '<strong>'+esc(Object.hasOwn(reportStates,s) ? reportStates[s] : s)+'</strong>';
  const logo = typeof owl==="string" && /^data:image\/png;base64,iVBORw0KGgo[A-Za-z0-9+/]+=*$/.test(owl) ?
    '<img width="38" height="38" alt="" src="'+owl+'">' : "";
  function cite(r,role) {
    if (!r) return "";
    const info = [r.id,r.date_registered||r.date_published,r.version && "Version "+r.version,
      r.preprint_doi||r.doi,r.article_doi && "Article DOI "+r.article_doi,
      r.truncated && "Shortened record",r.withdrawn && "Withdrawn"].filter(Boolean);
    return `<section><b>${b(role)}</b> · ${info.map(b).join(" · ")}
      <p>${b(r.title)}${r.url ? '<br><a rel="noreferrer" href="'+esc(r.url)+'">'+esc(r.url)+'</a>' : ""}</p>
      ${r.related?.length ? "<small>Related identifiers · "+r.related.map(b).join(" · ")+"</small>" : ""}</section>`;
  }
  function sources(p) {
    if (!p) return "";
    const days = p.publication_minus_registration_days;
    return `<h3>OSF records</h3>
      ${cite(p.registration,"Registration")}${cite(p.preprint,"Preprint")}
      <p>Registration link · ${b(p.link_status)}${days===null ? "" : " · Preprint date minus registration date = "+days+" calendar days"}</p>
      ${p.evidence_gaps.map(g=>"<p>"+b(g)+"</p>").join("")}`;
  }
  const excerpt = (label,text,where) => `<div><dt>${label}</dt><dd>${b(text||"No excerpt")}<small>${b(where||"Location unavailable")}</small></dd></div>`;
  function study(r,i) {
    return `<article><h2>${i+1}. ${b(r.label||"Study")}</h2>
      <p>${state(r.status)} · ${b(r.note)}</p>${sources(r.pair)}
      ${r.comparisons.map(c=>`<section><h3>${b(Object.hasOwn(reportFields,c.key)?reportFields[c.key]:c.key)}</h3>
        <p>${state(c.status)} · ${b(c.note)}</p><dl>${excerpt("Planned",c.planned,c.planSource)}
        ${excerpt("Reported",c.reported,c.reportSource)}</dl></section>`).join("")}
      ${r.finders.length ? "<h3>Finder checks</h3>" : ""}
      ${r.finders.map(f=>`<section><p>${b(f.ref)} · ${state(f.status)} · ${b(f.note)}</p>${cite(f.record,f.record?.source)}</section>`).join("")}</article>`;
  }
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<title>Research integrity report · Study Ledger</title><style>
*{box-sizing:border-box}body{max-width:58rem;margin:auto;padding:3vw;font:1rem/1.5 Arial,sans-serif;color:#20342f;overflow-wrap:anywhere}
h1,h2,h3{line-height:1.2;margin:.8em 0 .35em;break-after:avoid}h1,h2{font-family:Georgia,serif}h2{padding-top:.8em;border-top:2px solid #175c43}h3{font-size:1.1em}
a,strong,h3,header{color:#175c43}p{margin:.4em 0}small,footer{display:block;color:#40544e}img{vertical-align:middle}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1em;margin:.6em 0 1em}
dl div{border-inline-start:.22em solid #bfc8cb;padding-inline-start:.8em}dt{font-weight:bold}dd{margin:0}
section,footer{margin-top:1em}footer{border-top:1px solid #bfc8cb;padding-top:1em}
@media print{body{font-size:10pt;padding:0}section,dl div{break-inside:avoid}article+article{break-before:page}a{color:inherit}}
</style></head><body><header>${logo} <b>Study Ledger</b> · v${data.version} · ${data.generatedAt}</header>
<main><h1>Research integrity report</h1>
<p>${["reviewed","blocked","error"].map(s=>state(s)+" "+data.results.filter(r=>r.status===s).length).join(" · ")}</p>
<p>${reportScope}</p><p><b>${reportPrivacy}</b></p>${data.results.map(study).join("")}</main>
<footer>We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative.
<a href="https://openscholarshipframework.org/about/">About the Open Scholarship Framework</a></footer></body></html>`;
}
