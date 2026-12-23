"""Use explicit publication relationships. Never infer participant identity."""
NAME="Finder for Study Families"
REL={
    "ispreprintof":("preprint-of",False),"haspreprint":("preprint-of",True),
    "isversionof":("version-of",False),"hasversion":("version-of",True),
    "isnewversionof":("newer-than",False),"ispreviousversionof":("newer-than",True),
    "issupplementto":("supplement-to",False),"issupplementedby":("supplement-to",True),
    "ispartof":("part-of",False),"haspart":("part-of",True),
    "isidenticalto":("identified-as-same-work",False),
    "isprotocolfor":("protocol-for",False),"hasprotocol":("protocol-for",True),
    "isregisteredreportof":("registered-report-of",False),"hasregisteredreport":("registered-report-of",True),
    "isdatafor":("data-for",False),"hasdata":("data-for",True),
    "isderivedfrom":("derived-from",False),"issourceof":("derived-from",True),
    "isreviewof":("review-of",False),"hasreview":("review-of",True),
    "istranslationof":("translation-of",False),"hastranslation":("translation-of",True)}
def report(rows):
    edges,entries,trials,unresolved={},{},{},[]
    for r in rows:
        if r["state"]!="matched" or r.get("source")=="github":
            unresolved.append(r["position"])
            continue
        key=r["id"]
        m=r["record"]
        if key in entries:
            entries[key]["positions"].append(r["position"])
            entries[key]["selected_roles"].append(r["role"])
        else:
            entries[key]={"positions":[r["position"]],"doi":key,"date":m["date"] or None,"kind":m["kind"],
                          "selected_role":r["role"],"selected_roles":[r["role"]],"title":m["title"]}
        for t in m["trials"]: trials.setdefault(t,set()).add(key)
        for link in m["links"]:
            if link["relation"] not in REL: continue
            relation,reverse=REL[link["relation"]]
            a,b=key,link["doi"]
            if reverse: a,b=b,a
            edges.setdefault((a,relation,b),[]).append(r["position"])
    output=[]
    for (a,relation,b),positions in edges.items():
        output.append(dict(left=a,relation=relation,right=b,evidence_positions=sorted(set(positions)),
                           both_records_checked=a in entries and b in entries,
                           conflicting_direction=(b,relation,a) in edges and relation!="identified-as-same-work"))
    shared=[{"registry":t,"reports":sorted(ids)} for t,ids in trials.items() if len(ids)>1]
    duplicates=[e["positions"] for e in entries.values() if len(e["positions"])>1]
    timeline=sorted(entries.values(),key=lambda e:(e["date"] or "~",e["doi"]))
    return dict(publication_timeline=timeline,relationships=output,shared_trial_ids=shared,
                duplicate_doi_positions=duplicates,unresolved_positions=unresolved,
                review="Check eligibility, recruitment dates, sample sizes and outcomes before combining reports. Keep supplied roles distinct from registry facts.",
                limits="Dates describe publication metadata. Links and trial IDs do not establish participant overlap. Missing links do not establish independence. No records were merged.")
