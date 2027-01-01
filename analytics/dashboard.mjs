const OSF="openscholarshipframework.org";
const gateway="https://open-scholarship-analytics.john-e-tordoff.workers.dev";
const finderDomains=new Set(["biorxiv-finder.johnetordoff.chatgpt.site","medrxiv-finder.johnetordoff.chatgpt.site","arxiv-finder.johnetordoff.chatgpt.site","pubmed-central-finder.johnetordoff.chatgpt.site","finder-osf-preprints.johnetordoff.chatgpt.site","finder-osf-registrations.johnetordoff.chatgpt.site","regional-research-finders.johnetordoff.chatgpt.site","european-mcp-finders.johnetordoff.chatgpt.site","r1-research-finder.johnetordoff.chatgpt.site","american-research.johnetordoff.chatgpt.site","r1-repository-mcp-finders.johnetordoff.chatgpt.site","scientific-paper-translator.johnetordoff.chatgpt.site","us-government-funded-research.johnetordoff.chatgpt.site"]);
const domains=[
 ["biorxiv-finder.johnetordoff.chatgpt.site","Finder for bioRxiv","Aggregate tool outcomes"],
 ["medrxiv-finder.johnetordoff.chatgpt.site","Finder for medRxiv","Aggregate tool outcomes"],
 ["arxiv-finder.johnetordoff.chatgpt.site","Finder for arXiv","Claude route via gateway"],
 ["pubmed-central-finder.johnetordoff.chatgpt.site","Finder for PubMed Central","Claude route via gateway"],
 ["finder-osf-preprints.johnetordoff.chatgpt.site","Finder for OSF Preprints","Claude route via gateway"],
 ["finder-osf-registrations.johnetordoff.chatgpt.site","Finder for OSF Registrations","Claude route via gateway"],
 ["regional-research-finders.johnetordoff.chatgpt.site","Regional research Finders","Claude route via gateway"],
 ["european-mcp-finders.johnetordoff.chatgpt.site","European university Finders","Claude route via gateway"],
 ["r1-research-finder.johnetordoff.chatgpt.site","R1 university Finders","Claude route via gateway"],
 ["american-research.johnetordoff.chatgpt.site","American research Finder","Claude route via gateway"],
 ["r1-repository-mcp-finders.johnetordoff.chatgpt.site","R1 repository Finders","Claude route via gateway"],
 ["scientific-paper-translator.johnetordoff.chatgpt.site","Scientific paper translator","Claude route via gateway"],
 ["us-government-funded-research.johnetordoff.chatgpt.site","US government-funded research Finder","Claude route via gateway"],
 [OSF,"Open Scholarship Framework","AI integrations · consolidated"],
 ["study-ledger-research.pages.dev","Study Ledger","Existing public endpoint"],
 ["osf.openscholarshipframework.org","OSF Projects","Application"],
 ["git.openscholarshipframework.org","JetHub","Git hosting"],
 ["zenodo.openscholarshipframework.org","Zenodo","Repository integration"],
 ["api.openscholarshipframework.org","JSON API","Developer access"],
 ["vhsark.com","VHS Ark","Media archive"],
 ["johntordoff.com","John Tordoff","Personal website"]
];
const integrations=[
 ["chatgpt","ChatGPT","Measured route; existing shared installs are unattributed"],
 ["chatgpt-live","OSF Open · ChatGPT","Authenticated, keyed site-account counts; owner QA excluded"],
 ["chatgpt-editor","OSF Open Editor · private","Owner-only QA; never counted as external adoption"],
 ["chatgpt-editor-beta","OSF Open Editor · public beta","Authenticated, keyed site-account counts; owner QA excluded"],
 ["claude","Claude","Measured route; old shared endpoint unattributed"],
 ["claude-desktop","Claude Desktop","Measured remote route; local installs unobserved"],
 ["claude-duet","Claude Duet","Remote route ready"],
 ["claude-code","Claude Code","Remote route ready; local installs unobserved"],
 ["codex","Codex","Remote route ready; local installs unobserved"],
 ["gemini-cli","Gemini CLI","Remote route ready; local installs unobserved"],
 ["deepseek","DeepSeek","Remote route ready; local adapters unobserved"],
 ["copilot","GitHub Copilot","Remote route ready"],
 ["cursor","Cursor","Remote route ready"],
 ["vscode","VS Code","Remote route ready"],
 ["antigravity","Antigravity","Measured remote route; local installs unobserved"],
 ["registry","MCP Registry","Route ready; directory listing is not usage"],
 ["unattributed","Legacy shared MCP endpoint","Existing remote installations counted; platform unknown"]
];
const esc=x=>String(x??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const sum=(a,k)=>a.reduce((n,x)=>n+Number(x[k]||0),0);
const fmt=n=>Number(n).toLocaleString("en-US");
const headers={"content-type":"text/html; charset=utf-8","cache-control":"no-store","content-security-policy":"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'","referrer-policy":"no-referrer","x-content-type-options":"nosniff"};
function pluginMetricsPanel(data,domain){
 const observed=Array.isArray(data?.plugin_metrics)?data.plugin_metrics:null;
 const records=observed?.filter(r=>!domain||r.domain===domain)??[];
 const groups=new Map();
 for(const record of records){
   const key=JSON.stringify([record.plugin,record.domain,record.client]);
   const rows=groups.get(key)??[];rows.push(record);groups.set(key,rows);
 }
 const rows=[...groups.values()].map(group=>{
   const first=group[0],normal=group.filter(r=>r.traffic==="normal"&&r.kind==="tool_call"),
     ok=sum(normal.filter(r=>r.outcome==="success"),"events"),total=sum(normal,"events"),
     protocol=sum(group.filter(r=>r.traffic==="normal"&&r.kind==="protocol_request"),"events"),
     qa=sum(group.filter(r=>r.traffic==="qa"),"events"),bots=sum(group.filter(r=>r.traffic==="crawler"),"events"),
     slow=sum(normal.filter(r=>r.latency==="5s_plus"),"events");
   return `<tr><td><b>${esc(first.plugin)}</b><small>${esc(first.domain)}</small></td><td>${esc(first.client)}</td><td>${fmt(total)}</td><td>${fmt(ok)}</td><td>${fmt(total-ok)}</td><td>${fmt(protocol)}</td><td>${fmt(slow)}</td><td>${fmt(qa)}</td><td>${fmt(bots)}</td></tr>`;
 }).join("");
 return `<section class="panel"><h2>Exact Finder plugin usage</h2>
 <p>Measured gateway routes only; excludes direct, offline and unknown routes. Rows show observed traffic, not unique people or installations. QA/crawlers are separate; protocol failures are not tool attempts. Existing domain aggregates overlap and must not be added to these counts.</p>
 ${observed===null?"<p>Plugin-level data unavailable.</p>":rows?`<div class="table-wrap"><table><thead><tr><th>Finder</th><th>Platform route</th><th>Attempts</th><th>Successful</th><th>Failed</th><th>Protocol failures</th><th>5 sec+</th><th>QA excluded</th><th>Crawlers excluded</th></tr></thead><tbody>${rows}</tbody></table></div>`:"<p>No exact gateway observations in this window; other usage remains unknown.</p>"}</section>`;
}
function adoptionPanel(data,domain){
 const rows=Array.isArray(data?.accounts)?data.accounts.filter(r=>r.traffic==="normal"&&(!domain||r.domain===domain)):[];
 const cohortAvailable=Array.isArray(data?.accounts)&&rows.every(r=>Number.isFinite(r.returning_accounts));
 const cohortRows=rows.map(r=>`<tr><td>${esc(r.domain)}</td><td>${esc(r.client)}</td><td>${esc(r.source)}</td><td>${fmt(r.distinct_accounts)}</td><td>${Number.isFinite(r.returning_accounts)?fmt(r.returning_accounts):"—"}</td><td>${fmt(r.account_calls)}</td></tr>`).join("");
 const evidence=Array.isArray(data?.success_evidence)?data.success_evidence:null;
 const records=evidence?.filter(r=>!domain||r.domain===domain)??[];
 const groups=new Map();
 for(const r of records){
   const key=JSON.stringify([r.domain,r.plugin,r.client,r.operation]);
   const a=groups.get(key)??[];a.push(r);groups.set(key,a);
 }
 const counts=(rows,source)=>sum(rows.filter(r=>r.evidence===source),"events");
 const detail=[...groups.values()].sort((a,b)=>sum(b,"events")-sum(a,"events")).map(a=>{
   const r=a[0];
   return `<tr><td>${esc(r.domain)}<small>${esc(r.plugin||"Exact plugin unknown")}</small></td><td>${esc(r.client)}</td><td>${esc(r.operation)}</td><td>${fmt(counts(a,"native_account"))}</td><td>${fmt(counts(a,"linked_account"))}</td><td>${fmt(counts(a,"unknown"))}</td><td>${fmt(counts(a,"verified_qa"))}</td><td>${fmt(counts(a,"automation_hint"))}</td></tr>`;
 }).join("");
 return `<section class="panel"><h2>Measured adoption and returning accounts</h2>
 <p>Account-platform-domain pairs with successful calls; returning means active on at least two different UTC days within the observed window. Each scope is separate. These are not unique people; anonymous traffic is unknown.</p>
 <p>Account window: ${esc(data?.account_window_from??"unavailable")} to ${esc(data?.to??"unavailable")}.</p>
 ${!cohortAvailable?"<p>Returning-account data unavailable.</p>":cohortRows?`<div class="table-wrap"><table><thead><tr><th>Domain</th><th>Platform route</th><th>Account source</th><th>Distinct measured accounts</th><th>Returning accounts</th><th>Successful calls</th></tr></thead><tbody>${cohortRows}</tbody></table></div>`:"<p>No measured account rows in this window. External users remain unknown.</p>"}
 </section><section class="panel"><h2>Successful operations by source evidence</h2>
 <p>These detail counts overlap existing successes; do not add them. Account evidence does not prove a human or usefulness. Unknown includes unlinked and opted-out callers. Only verified exact gateway routes identify individual plugins; other operation categories may be unmeasured.</p>
 ${evidence===null?`<p>Source evidence ${data?.success_evidence_enabled===false?"disabled":"unavailable"}.</p>`:detail?`<div class="table-wrap"><table><thead><tr><th>Product / plugin</th><th>Platform route</th><th>Operation</th><th>Native account</th><th>Linked account</th><th>Unknown</th><th>QA</th><th>Crawler hint</th></tr></thead><tbody>${detail}</tbody></table></div>`:"<p>No source evidence observed for this window; no historical backfill.</p>"}
 </section>`;
}
function workflowPanel(data,domain){
 const observed=Array.isArray(data?.workflow_metrics)?data.workflow_metrics:null;
 const rows=observed?.filter(r=>!domain||r.domain===domain)??[];
 const normal=rows.filter(r=>r.traffic==="normal");
 const qa=sum(rows.filter(r=>r.traffic==="qa"),"reports");
 const conversions=sum(normal.filter(r=>r.conversion==="converted"),"reports");
 const eligible=conversions+sum(normal.filter(r=>r.conversion==="search_no_retrieval"),"reports");
 const incomplete=sum(normal.filter(r=>r.conversion==="incomplete"),"reports");
 const groups=new Map();
 for(const r of normal){
   const key=JSON.stringify([r.domain,r.plugin,r.client,r.sequence]);
   const entry=groups.get(key)??[];entry.push(r);groups.set(key,entry);
 }
 const details=[...groups.values()].sort((a,b)=>sum(b,"reports")-sum(a,"reports")).map(a=>{
   const r=a[0],converted=sum(a.filter(x=>x.conversion==="converted"),"reports"),
     searched=converted+sum(a.filter(x=>x.conversion==="search_no_retrieval"),"reports");
   return `<tr><td>${esc(r.plugin||r.domain)}</td><td>${esc(r.client)}</td><td>${esc(r.sequence.split(">").join(" → "))}</td><td>${fmt(sum(a,"reports"))}</td><td>${fmt(converted)} / ${fmt(searched)}</td></tr>`;
 }).join("");
 return `<section class="panel"><h2>Opt-in workflow and search-to-retrieval conversion</h2>
 <p>Client-reported summaries, not unique people or independently verified sessions. A completed workflow converts when a successful search precedes a successful retrieval; record linkage is not measured. Incomplete/truncated summaries and QA are excluded from the denominator. Compatible clients must explicitly opt in.</p>
 ${observed===null?`<p>Workflow reporting ${data?.workflow_enabled===false?"disabled":"unavailable"}.</p>`:
 `<p><b>${eligible?(100*conversions/eligible).toFixed(1)+"%":"Not measured"}</b> · ${fmt(conversions)} converted / ${fmt(eligible)} eligible completed search reports · ${fmt(incomplete)} incomplete · ${fmt(qa)} excluded QA.</p>
 ${details?`<div class="table-wrap"><table><thead><tr><th>Product / plugin</th><th>Platform route</th><th>Sequence</th><th>Reports</th><th>Converted / eligible</th></tr></thead><tbody>${details}</tbody></table></div>`:"<p>No external workflow reports received in this window.</p>"}`}</section>`;
}
function layout(domain,range,data,error){
 const all=!domain;const label=all?"OSF AI integrations":domains.find(x=>x[0]===domain)[1];
 const records=(data?.daily??[]).filter(x=>all?x.domain===OSF||x.domain==="study-ledger-research.pages.dev":x.domain===domain);
 const active=(data?.active??[]).filter(x=>all?x.domain===OSF||x.domain==="study-ledger-research.pages.dev":x.domain===domain);
 const accountRows=(data?.accounts??[]).filter(x=>(all?x.domain===OSF||x.domain==="study-ledger-research.pages.dev":x.domain===domain)&&x.traffic==="normal");
 const finder=finderDomains.has(domain);
 const accountData=!finder&&Boolean(data&&Array.isArray(data.accounts));
 const tool=records.filter(x=>x.kind==="tool_call");
 const actual=all||domain===OSF||domain==="study-ledger-research.pages.dev"||finder;
 const has=Boolean(data)&&actual&&(!finder||tool.length>0);const calls=sum(tool,"successes"),attempts=sum(tool,"attempts"),qa=sum(records,"qa"),bots=sum(records,"known_bots");
 const unique=sum(active,"active_installations"),repeat=sum(active,"repeat_installations");
 const path=domain?"/domain/"+encodeURIComponent(domain):"/";
 const card=(name,value,desc)=>`<section class="metric"><div>${esc(name)}</div><strong>${esc(value)}</strong><small>${esc(desc)}</small></section>`;
 const days=[];if(data)for(let i=0;i<range;i++){const d=new Date(Date.parse(data.to+"T00:00:00Z")-i*86400000).toISOString().slice(0,10);days.unshift({date:d,value:sum(tool.filter(r=>r.day===d),"successes")});}
 const max=Math.max(1,...days.map(d=>d.value));
 const bars=days.map(d=>`<div class="bar" title="${d.date}: ${d.value} successful calls" aria-label="${d.date}: ${d.value} successful calls"><span style="height:${Math.max(d.value?3:0,100*d.value/max)}%"></span></div>`).join("");
 const endpoint=id=>finder?"https://"+domain+"/mcp":id==="chatgpt-editor-beta"?"https://osf-open-beta.johnetordoff.chatgpt.site/mcp":id==="chatgpt-editor"?"Owner-private plugin":id==="chatgpt-live"?"https://osf-open-research.johnetordoff.chatgpt.site/mcp":id==="unattributed"?"https://study-ledger-research.pages.dev/mcp":domain==="study-ledger-research.pages.dev"?"https://study-ledger-research.pages.dev/mcp/"+id:gateway+"/mcp/"+id;
 const visibleIntegrations=finder?[["chatgpt-live","ChatGPT Finder","Aggregate only; account identity and installations unmeasured"]]:integrations;
 const rows=visibleIntegrations.map(([id,name,status])=>{const t=tool.filter(x=>x.client===id),a=active.filter(x=>x.client===id),observed=has,native=accountRows.filter(x=>x.client===id&&x.source==="native"),linked=accountRows.filter(x=>x.client===id&&x.source==="linked");return `<tr><td><b>${esc(name)}</b><small>${esc(status)}</small></td><td>${observed?fmt(sum(t,"successes")):"—"}</td><td>${observed?fmt(sum(t,"attempts")):"—"}</td><td>${observed?fmt(sum(t,"qa")):"—"}</td><td>${accountData&&observed&&["chatgpt-live","chatgpt-editor-beta"].includes(id)?fmt(sum(native,"distinct_accounts")):"—"}</td><td>${accountData&&observed&&id!=="chatgpt-editor"&&id!=="chatgpt-editor-beta"?fmt(sum(linked,"distinct_accounts")):"—"}</td><td>${sum(a,"active_installations")?fmt(sum(a,"active_installations")):"—"}</td><td><code>${esc(endpoint(id))}</code></td></tr>`}).join("");
 const domainRows=domains.map(([d,name,kind])=>`<a class="domain ${domain===d?"selected":""}" href="/domain/${encodeURIComponent(d)}?days=${range}"><b>${esc(name)}</b><small>${esc(d)}</small><span>${esc(kind)}</span></a>`).join("");
 const website=records.filter(x=>x.kind!=="tool_call");

 const qualityAvailable=Boolean(data&&Array.isArray(data.quality))&&(!finder||tool.length>0);
 const relevant=x=>all?x.domain===OSF||x.domain==="study-ledger-research.pages.dev":x.domain===domain;
 const q=(data?.quality??[]).filter(relevant),normalQ=q.filter(x=>x.traffic==="normal"),qaQ=q.filter(x=>x.traffic==="qa");
 const feedback=(data?.feedback??[]).filter(relevant),normalFeedback=feedback.filter(x=>x.traffic==="normal"),qaFeedback=feedback.filter(x=>x.traffic==="qa");
 const operationLabels={osf_search:"Find research",osf_fetch:"Read record",osf_files:"Browse files",osf_contributors:"View contributors",osf_compare:"Compare studies",osf_edit_status:"Check editing access",osf_edit_read:"Read editable metadata",osf_edit_preview:"Preview changes",osf_edit_review:"Review changes",osf_edit_apply:"Apply changes",osf_edit_cancel:"Cancel changes",other:"Other / rejected operation"};
 const purposeLabels={find_research:"Find research",read_study:"Read studies",compare_research:"Compare research",browse_files:"Browse files / contributors",edit_metadata:"Review or edit metadata",publish_research:"Publish research",other:"Other"};
 const operationRows=[...new Set(normalQ.map(x=>x.client+"|"+x.operation))].map(k=>{const [client,op]=k.split("|"),r=normalQ.filter(x=>x.client===client&&x.operation===op),n=sum(r,"events"),ok=sum(r.filter(x=>x.outcome==="success"),"events");return {client,op,n,ok,slow:sum(r.filter(x=>x.latency==="5s_plus"),"events")}}).sort((a,b)=>b.n-a.n).map(r=>`<tr><td>${esc(integrations.find(x=>x[0]===r.client)?.[1]??r.client)}</td><td>${esc(operationLabels[r.op]??r.op)}</td><td>${fmt(r.n)}</td><td>${fmt(r.ok)}</td><td>${fmt(r.n-r.ok)}</td><td>${fmt(r.slow)}</td></tr>`).join("");
 const purposeRows=[...new Set(normalFeedback.map(x=>x.client+"|"+x.purpose))].map(k=>{const [client,purpose]=k.split("|"),r=normalFeedback.filter(x=>x.client===client&&x.purpose===purpose);return `<tr><td>${esc(integrations.find(x=>x[0]===client)?.[1]??client)}</td><td>${esc(purposeLabels[purpose]??purpose)}</td><td>${fmt(sum(r,"votes"))}</td><td>${fmt(sum(r.filter(x=>x.rating==="helpful"),"votes"))}</td><td>${fmt(sum(r.filter(x=>x.rating==="partly"),"votes"))}</td><td>${fmt(sum(r.filter(x=>x.rating==="not_helpful"),"votes"))}</td></tr>`}).join("");
 const feedbackIssues=[...new Set(normalFeedback.filter(x=>x.issue!=="none").map(x=>x.issue))].map(i=>({issue:i,count:sum(normalFeedback.filter(x=>x.issue===i),"votes")})).sort((a,b)=>b.count-a.count);
 const prior=sum(tool,"successes")-sum(normalQ.filter(x=>x.outcome==="success"),"events");
 const qualityPanel=actual?`<section class="panel"><h2>Tool quality and research workflows</h2><p>Operation categories describe the tool used, not the user's actual query. Technical success does not prove research usefulness or accuracy. Quality coverage began December 18, 2026.</p><p>${qualityAvailable?fmt(sum(normalQ,"events")):"—"} measured normal-labelled operations · ${qualityAvailable?fmt(sum(normalQ.filter(x=>x.outcome==="success"),"events")):"—"} successful · ${qualityAvailable?fmt(sum(qaQ,"events")):"—"} QA operations separate${qualityAvailable&&prior>0?" · "+fmt(prior)+" prior successful calls have no operation-level detail":""}.</p>${operationRows?`<div class="table-wrap"><table><thead><tr><th>Integration</th><th>Operation</th><th>Events</th><th>Success</th><th>Other outcomes</th><th>5 sec+ </th></tr></thead><tbody>${operationRows}</tbody></table></div>`:"<p>No normal-labelled operation details recorded yet.</p>"}</section><section class="panel"><h2>User feedback</h2><p>Voluntary, self-reported daily responses. No research content or free text is collected. QA responses excluded.</p><p>${qualityAvailable?fmt(sum(normalFeedback,"votes")):"—"} external feedback responses · ${qualityAvailable?fmt(sum(qaFeedback,"votes")):"—"} QA responses excluded.</p>${purposeRows?`<div class="table-wrap"><table><thead><tr><th>Integration</th><th>Reported purpose</th><th>Responses</th><th>Helpful</th><th>Partly</th><th>Not helpful</th></tr></thead><tbody>${purposeRows}</tbody></table></div>`:"<p>No external feedback submitted yet.</p>"}${feedbackIssues.length?`<p>Reported issues: ${feedbackIssues.map(x=>esc(x.issue)+": "+fmt(x.count)).join(" · ")}</p>`:""}<p><a href="https://osf-open-research.johnetordoff.chatgpt.site/feedback">Public feedback form</a> · <a href="https://github.com/Johnetordoff/osf-open/issues">Support and bug reports</a></p></section>`:"";

 return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(label)} · Analytics</title><style>
 :root{color-scheme:dark;--bg:#0d1520;--panel:#142130;--edge:#263a4e;--text:#eef4fa;--muted:#9bb0c4;--mint:#72d7ba;--blue:#8cb9f5}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif}a{color:var(--blue);text-decoration:none}a:focus-visible,button:focus-visible{outline:2px solid var(--mint);outline-offset:3px}header{border-bottom:1px solid var(--edge);padding:18px 4vw;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}.brand{color:var(--text);font-weight:700;letter-spacing:-.03em;font-size:1.19rem}.pill{border:1px solid #315b52;border-radius:999px;padding:5px 12px;color:var(--mint);font-size:.85rem}.shell{display:grid;grid-template-columns:minmax(220px,275px) minmax(0,1fr);max-width:1600px;margin:auto}.sidebar{border-right:1px solid var(--edge);padding:25px 15px}.sidebar h2{font-size:.8rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin:16px 9px}.domain{display:block;border:1px solid transparent;border-radius:9px;padding:12px 10px;color:var(--text);margin-bottom:4px}.domain:hover,.selected{background:var(--panel);border-color:var(--edge)}.domain small,.domain span{display:block;font-size:.8rem;color:var(--muted);overflow-wrap:anywhere}.domain span{margin-top:3px}.dashboard{padding:32px clamp(18px,4vw,46px) 50px;min-width:0}.top{display:flex;align-items:flex-start;justify-content:space-between;gap:15px;flex-wrap:wrap}h1{font-size:clamp(1.8rem,4vw,2.65rem);line-height:1.05;letter-spacing:-.045em;margin:0 0 9px}p{margin:0 0 12px;color:var(--muted)}h2{font-size:1.15rem;margin:0 0 14px}nav.range{display:flex;gap:4px;border:1px solid var(--edge);padding:4px;border-radius:8px}nav.range a{padding:6px 11px;color:var(--muted);border-radius:5px;white-space:nowrap}nav.range a.on{background:#274657;color:white}.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:24px 0}.metric,.panel{background:var(--panel);border:1px solid var(--edge);border-radius:12px;padding:17px}.metric div{font-size:.85rem;color:var(--muted)}.metric strong{display:block;font-size:2.1rem;line-height:1.12;letter-spacing:-.045em;font-variant-numeric:tabular-nums;margin:12px 0}.metric small,td small{display:block;color:var(--muted);font-size:.82rem}.notice{padding:13px 16px;background:#1d352f;border:1px solid #2d5448;border-radius:8px;color:#b4e7d7;margin:12px 0}.notice.error{background:#3b2a26;border-color:#704735;color:#f6c5a9}.panel{margin:15px 0}.chart{height:145px;display:flex;align-items:flex-end;gap:3px;border-bottom:1px solid var(--edge);padding:10px 0 0}.bar{flex:1;min-width:1px;height:100%;display:flex;align-items:flex-end}.bar span{background:var(--mint);width:100%;border-radius:3px 3px 0 0}.axis{display:flex;justify-content:space-between;color:var(--muted);font-size:.8rem;margin-top:7px}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left;font-size:.9rem}th{color:var(--muted);font-weight:500;font-size:.78rem;text-transform:uppercase;letter-spacing:.045em;border-bottom:1px solid var(--edge)}td,th{padding:12px 9px;vertical-align:top}td{border-bottom:1px solid var(--edge)}td:last-child{max-width:250px}code{font-size:.75rem;color:#b4c8df;overflow-wrap:anywhere}footer{margin-top:30px;padding-top:20px;border-top:1px solid var(--edge);font-size:.84rem;color:var(--muted)}.muted{color:var(--muted)}@media(max-width:1000px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:720px){.shell{display:block}.sidebar{border-right:0;border-bottom:1px solid var(--edge);display:flex;overflow-x:auto;padding:10px;gap:5px}.sidebar h2{display:none}.domain{min-width:180px;padding:10px}.dashboard{padding:22px 14px}.metrics{gap:8px}.metric{padding:12px}.metric strong{font-size:1.8rem}nav.range a{padding:6px 9px}}
 </style></head><body><header><a class="brand" href="/">Open Scholarship Analytics</a><div class="pill">Private console · Free plan</div></header><div class="shell"><aside class="sidebar" aria-label="Domain dashboards"><h2>Domain dashboards</h2><a class="domain ${all?"selected":""}" href="/?days=${range}"><b>OSF integrations overview</b><small>All measurement channels</small></a>${domainRows}</aside><main class="dashboard"><div class="top"><div><h1>${esc(label)}</h1><p>${actual?"Research adoption and successful AI calls":"Independent domain analytics"}</p></div><nav class="range" aria-label="Date range">${[7,30,90].map(n=>`<a class="${n===range?"on":""}" href="${path}?days=${n}">${n} days</a>`).join("")}</nav></div>
 ${error?`<div class="notice error" role="status">Collector unavailable. No current counts are asserted. ${esc(error)}</div>`:data?`<div class="notice">Collector connected · ${esc(data.from)} to ${esc(data.to)} UTC · Coverage begins when callers use measured routes.</div>`:""}
 <div class="metrics">${card("Native site-account pairs",actual&&accountData?fmt(sum(accountRows.filter(x=>x.source==="native"),"distinct_accounts")):"—","Authenticated accounts; not deduplicated across Sites")}${card("Linked account-platform pairs",actual&&accountData?fmt(sum(accountRows.filter(x=>x.source==="linked"),"distinct_accounts")):"—","Opt-in account links; not provider IDs or unique people")}${card(actual?"Successful tool calls":"Successful recorded events",actual?(has?fmt(calls):"—"):(website.length?fmt(sum(website,"successes")):"—"),actual?(finder?"Site aggregate only; coverage begins after first verified event":"Instrumented gateway only"):"Website or server adapter not yet connected")}${card("Opt-in active installations",unique?fmt(unique):"—","Not people. Explicit opt-in; month-to-date window")}${card("Repeat installations",repeat?fmt(repeat):"—","Observed on multiple days; opt-in only")}</div>
 ${actual?`<section class="panel"><h2>Successful calls by day</h2>${has?`<div class="chart" role="img" aria-label="Daily successful tool calls">${bars}</div><div class="axis"><span>${esc(data.from)}</span><span>${esc(data.to)}</span></div>`:"<p>Live chart unavailable.</p>"}<p style="margin-top:12px">${has?fmt(attempts):"—"} measured attempts · ${has?fmt(qa):"—"} QA events excluded · ${has?fmt(bots):"—"} known crawler events excluded. Unidentified automation may remain.</p></section><section class="panel"><h2>AI integration coverage</h2><p>Distinct native accounts come from verified Site sign-in. Distinct linked accounts come from voluntary signed account links; repeat calls are deduplicated per platform, not across platforms. A zero means no measured account, not zero users. Anonymous, unlinked and offline traffic cannot be assigned to people. Account window: ${esc(data?.account_window_from??"unavailable")} to ${esc(data?.to??"unavailable")}.</p><div class="table-wrap"><table><thead><tr><th>Integration</th><th>Successes</th><th>Attempts</th><th>Excluded QA / owner</th><th>Distinct native accounts</th><th>Distinct linked accounts</th><th>Opt-in installations</th><th>Measurement endpoint</th></tr></thead><tbody>${rows}</tbody></table></div></section>`:`<section class="panel"><h2>Traffic and usage metrics</h2><p>${website.length?"Authenticated server events received.":"Awaiting a domain-specific source connection. No traffic or people counts are asserted."}</p><table><thead><tr><th>Metric</th><th>Observed</th></tr></thead><tbody>${["page_view","download","referral"].map(k=>`<tr><td>${esc(k.replaceAll("_"," "))}</td><td>${website.some(x=>x.kind===k)?fmt(sum(website.filter(x=>x.kind===k),"successes")):"—"}</td></tr>`).join("")}</tbody></table></section>`}
 ${actual?adoptionPanel(data,domain):""}
 ${actual?workflowPanel(data,domain):""}
 ${all||finder?pluginMetricsPanel(data,domain):""}
 ${qualityPanel}
 <section class="panel"><h2>Evidence and measurement limits</h2><p>GitHub traffic baseline, checked December 18, 2026: 0 views and 0 clones in the preceding 14 days. This is historical repository traffic, not a user count.</p><p><a href="https://github.com/Johnetordoff/osf-open/graphs/traffic">Repository traffic insights</a> · <a href="${gateway}/privacy">Measurement privacy</a> · <a href="https://dash.cloudflare.com/34750316e0be2ab9eb5cb2e3c98e3737/workers/plans">Free plan confirmation</a></p><p>Metrics start at instrumentation, do not recover past use, and do not estimate people from IP addresses. Domain dashboards share a consistent layout; unknown data stays unknown.</p></section><footer>Open Scholarship Framework · owner-only dashboard · no paid analytics subscriptions. ${data?"Collector v"+esc(data.version):""}<div style="margin-top:.6rem;font-size:14px;line-height:1.55;overflow-wrap:anywhere">We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. <a href="https://openscholarshipframework.org/about/" rel="noreferrer" style="text-decoration:underline;text-underline-offset:.16em">About the Open Scholarship Framework</a></div></footer></main></div></body></html>`;
}
export default {async fetch(req,env){const u=new URL(req.url);let domain=null;if(u.pathname.startsWith("/domain/")){try{domain=decodeURIComponent(u.pathname.slice(8));}catch{return new Response("Not found",{status:404});}if(!domains.some(d=>d[0]===domain))return new Response("Not found",{status:404});}else if(u.pathname!=="/")return new Response("Not found",{status:404});if(req.method!=="GET")return new Response("Method not allowed",{status:405});const n=Number(u.searchParams.get("days")||30),range=[7,30,90].includes(n)?n:30;let data,error;try{if(!env.ANALYTICS_READ_TOKEN)throw Error("Not configured");const result=await fetch((env.ANALYTICS_ORIGIN||gateway)+"/stats?days="+range,{headers:{authorization:"Bearer "+env.ANALYTICS_READ_TOKEN}});if(!result.ok)throw Error("Status "+result.status);data=await result.json();if(!Array.isArray(data.daily)||!Array.isArray(data.active))throw Error("Invalid response");}catch(e){error="Check collector connectivity.";}return new Response(layout(domain,range,data,error),{headers});}};


