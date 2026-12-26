"""Read version-specific license evidence. This is not a permission grant."""
import datetime as dt
import re
NAME="Finder for Reuse Rights"
SCOPES={"unspecified":"version not stated"}

def interpret(t,today):
    uri=t["uri"].lower()
    scope=t["scope"].lower()
    start=t["starts"]
    if scope in ("tdm","text-mining"): return "text-mining-only"
    if start and (len(start)!=10 or start>today): return "check-effective-date"
    if scope not in ("record","repository","vor","am","submitted-version","unspecified"): return "scope-unclear"
    match=re.fullmatch(r"https?://creativecommons\.org/licenses/(by(?:-nc)?(?:-nd|-sa)?)/(4\.0|3\.0|2\.5|2\.0|1\.0)(?:/(?:legalcode|deed(?:\.[a-z_-]+)?)?)?",uri)
    if match: return "CC "+match[1].upper()+" "+match[2]
    if re.fullmatch(r"https?://creativecommons\.org/publicdomain/zero/1\.0(?:/(?:legalcode|deed(?:\.[a-z_-]+)?)?)?",uri):
        return "CC0 1.0"
    if scope=="repository" and t["label"] not in ("","NOASSERTION","NONE","OTHER"):
        return "repository SPDX "+t["label"]
    return "review-source"

def report(rows,today=None):
    today=today or dt.datetime.now(dt.timezone.utc).date().isoformat()
    decisions=[]
    for r in rows:
        d=dict(position=r["position"],part=r["part"],purpose=r["purpose"],state="unverified",checks=[])
        decisions.append(d)
        if r["state"]!="matched":
            d["checks"].append("Verify the identifier or resolve the provider hold before relying on any terms.")
            continue
        m=r["record"]
        findings=[dict(scope=t["scope"],signal=interpret(t,today),term_index=i)
                  for i,t in enumerate(m["terms"],1)]
        d["findings"]=findings
        usable=[f for f in findings if f["signal"].startswith(("CC ","CC0 ","repository SPDX "))]
        candidates={(u["scope"],u["signal"]) for u in usable}
        if not findings:
            d["state"]="no-terms-found"
        elif len(candidates)==1 and not m["evidence_incomplete"] and all(
                f in usable or f["signal"]=="text-mining-only" for f in findings):
            d["state"]="license-indicated"
        else: d["state"]="manual-review"
        if r["part"]!="whole":
            d["state"]="check-item-credit"
            d["checks"].append("Read the individual credit line, exclusions and third-party terms. Do not inherit the parent license.")
        if r["role"] in ("code","data") and m["kind"].lower() not in (
                ("software","software repository") if r["role"]=="code" else ("dataset",)):
            d["state"]="manual-review"
            d["checks"].append("Find the requested material's own record. The selected type differs.")
        if d["state"]=="license-indicated":
            scope,label=next(iter(candidates))
            if scope=="repository":
                d["checks"].append("Verify the LICENSE and NOTICE files at your exact commit. Inspect bundled components separately.")
            else:
                by=", ".join(m["creators"]) or "[verify creators]"
                if m["creators_incomplete"]: by+=" [check full credits]"
                term=m["terms"][usable[0]["term_index"]-1]
                d["attribution_draft"]=f'{by}. {m["title"]}. {r["url"]}. {label} ({SCOPES.get(scope,scope)}), {term["uri"]}. Changes [describe or state none].'
                d["checks"].append("Confirm the exact version and credit requirements with the source.")
                if scope=="unspecified":
                    d["checks"].append("The publisher did not tell Crossref which version this license covers. Check the license line on the article page.")
            if "-NC" in label and r["purpose"]=="commercial":
                d["checks"].append("Commercial reuse needs separate review of noncommercial terms and any additional permission.")
            if "-ND" in label and r["purpose"]=="adapt":
                d["checks"].append("Review the restriction on sharing adaptations before distributing changes.")
            if "-SA" in label: d["checks"].append("Check ShareAlike requirements for adaptations.")
        else:
            d["checks"].append("Inspect the rights statement or ask the rightsholder. Do not infer permission from free access.")
    return dict(as_of=today,items=decisions,limits="Metadata evidence and draft credit only. No legal clearance, rights transfer or permission request. Term indices refer to each matched record's terms list.")
