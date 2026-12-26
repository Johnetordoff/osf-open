"""Inventory promised materials separately from the availability of public metadata."""
NAME="Finder for Missing Data & Code"
TYPES={"dataset":"data","software":"code","software repository":"code","component":"component","supplementary-material":"supplement"}
LINKS={"issupplementedby","hasdata","hassoftware","haspart","issourceof"}
def report(rows):
    indexed={r["id"] for r in rows if r["state"]=="matched" and r["source"]!="github"}
    checks,leads,summary=[],[],{}
    for r in rows:
        role=r["role"]
        outcome="unverified"
        action="Obtain a stable public identifier from the authors or availability statement."
        if r["state"]=="matched":
            m=r["record"]
            actual=TYPES.get(m["kind"].lower(),"other")
            if role=="auto": role=actual
            if role in ("data","code","supplement") and role!=actual:
                outcome="check-kind"
                action="The source type does not confirm the requested material. Check the item or locate its own identifier."
            elif m["access"] in ("restricted","embargoed","metadata-only","disabled","conflict"):
                outcome="access-review"
                action="Check the repository access instructions and embargo. Do not attempt to bypass restrictions."
            elif role in ("data","code","supplement"):
                outcome="metadata-found"
                action={"data":"Compare variables, release, format and access terms with the paper.",
                        "code":"Check commit, environment, dependencies, execution instructions and license.",
                        "supplement":"Compare supplement number, version and contents with the cited paper."}[role]
            else:
                outcome="source-record"
                action="Compare the availability statement with each expected asset. Add missing data, code or supplement slots."
            for link in m["links"]:
                if link["relation"] in LINKS:
                    leads.append(dict(position=r["position"],relation=link["relation"],target=link["doi"],
                                      target_checked=link["doi"] in indexed))
        elif r.get("http")==404:
            outcome="unresolved-link"
            action="Check for a changed ID, private resource or different DOI registry. A 404 alone cannot prove deletion."
        elif r.get("reason")!="missing or unsupported public identifier":
            action="Wait for provider availability and respect the reported hold before checking again."
        checks.append(dict(position=r["position"],expected=role,outcome=outcome,next_step=action))
        summary[outcome]=summary.get(outcome,0)+1
    return dict(checklist=checks,counts_by_position=summary,related_materials=leads,
                limits="Only selected records and explicit links were inspected. A metadata match does not verify file access, completeness or reproducibility. Nothing was downloaded or executed from the repositories.")
