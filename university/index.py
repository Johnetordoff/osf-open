"""Build the offline directory from per-source CSV. The importer never visits campus URLs."""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import defaultdict, Counter
from urllib.parse import urlsplit
from pathlib import Path
from build import HERE, ROOT, data, profiles, pack, write

LIKELY = "University likely"
OTHER = "Other or uncertain"
ONLY = "Directory only"
AIRE = re.compile(r"[a-zA-Z0-9_]{1,64}::[a-zA-Z0-9._-]{1,128}")
HARVARD = "S4377196806"


def clean(value, size=300):
    text = re.sub(r"<[^>]*>|(?:https?://|www\.)\S+|\S+@\S+\.\S+", " ", value or "", flags=re.I)
    return " ".join("".join(c if unicodedata.category(c)[0]!="C" else " " for c in text).split())[:size]


def address(value):
    try:
        u = urlsplit(value)
        if (u.scheme not in ("https","http") or not u.hostname or u.query or u.fragment
                or u.port or u.username is not None or u.password is not None or len(value)>500
                or re.search(r"[\s\\<>]|(?:\?|#|@)|\.\.|%(?:0[ad]|2f|3f|5c)", value, re.I)):
            return "", ""
        host = u.hostname.encode("idna").decode("ascii").lower()
        if not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}",host):
            return "", ""
        if host.split(".")[-1] in {"local","internal","test","invalid","example","onion","localhost"}:
            return "", ""
        key = host + u.path.rstrip("/")
        return key, "https://"+key if u.scheme=="https" else ""
    except (ValueError,UnicodeError):
        return "", ""


def resolve(rows):
    """Apply reviewed decisions where several index IDs describe one repository.

    The canonical ID gets the institution its index left out and its local Finder, so it ranks first.
    Alternate IDs stay separate and usable, because each belongs to a different index.
    """
    for key, fact in json.loads((HERE/"identifiers.json").read_text(encoding="utf-8")).items():
        if any(rows[a]["slug"] or rows[a]["institution"]!=fact["institution"] for a in fact["alternates"]):
            raise ValueError("Check alternate source identity")
        row=rows[key]
        if row["url"]!=fact["url"]:
            raise ValueError("Canonical source moved")
        row.update({k:fact[k] for k in ("slug","name","institution","country")},scope=LIKELY)
    return rows


def order(rows):
    return sorted(rows.values(),key=lambda r:(r["scope"]!=LIKELY,r["name"].casefold(),r["id"]))


def directory(path):
    named={r["id"]:r for r in profiles()}
    rows={}
    by_url=defaultdict(list)
    with path.open(encoding="utf-8") as stream:
        for raw in csv.DictReader(stream):
            alex,aire=raw["openalex"],raw["openaire"]
            key=alex or aire
            if key in rows or bool(alex)==bool(aire) or not (re.fullmatch(r"S[1-9]\d{0,19}",alex) or AIRE.fullmatch(aire)):
                raise ValueError("Use a validated --per-source inventory")
            host,url=address(raw["website"])
            if host:
                by_url[host].append(key)
            institution=clean(raw["institution"])
            label=clean(raw["name"]) or institution or key
            codes={c for c in raw["country"].split(" | ") if re.fullmatch("[A-Z]{2}",c) and c not in {"EU","XX","ZZ"}}
            country=codes.pop() if len(codes)==1 else ""
            source="OpenAlex" if alex else "OpenAIRE"
            route=source
            if (alex and not int(raw["openalex_works"])) or "opendata.pku.edu.cn" in raw["website"] or "scholarscompass.vcu.edu" in raw["website"] or key=="S4377196340":
                route=ONLY
            regs=[source]
            likely=raw["ror_education"]=="yes"
            if likely:
                regs.append("ROR")
            aliases=clean(raw["aliases"],500)
            slug=""
            if key in named:
                p=named[key]
                aliases=(label+" "+aliases).strip()
                label,institution,country,slug=p["name"],p["institution"],p["country"],p["slug"]
                likely=True
                if route!=p["route"]:
                    raise ValueError("Check changed source profile")
            if key=="S4306400425":
                url="https://dspace.mit.edu/home"
            if key=="S4306402154":
                url="https://repository.dl.itc.u-tokyo.ac.jp/"
            if key==HARVARD:
                slug="finder-for-harvard-dataverse"
            rows[key]=dict(id=key,name=label,institution=institution,country=country,url=url,aliases=aliases,
                registries=regs,scope=LIKELY if likely else OTHER,route=route,slug=slug)
    # Keep different index IDs separate. Supplement only one unambiguous website match.
    for line in (HERE/"supplements.jsonl").read_text(encoding="utf-8").splitlines():
        platform,name,org,country,website,evidence=json.loads(line)
        host,url=address(website)
        if not host or not url:
            continue
        ids=by_url[host]
        if len(ids)==1:
            r=rows[ids[0]]
            if not r["country"] or r["country"]==country:
                r.update(scope=LIKELY,country=country,url=url)
                r["institution"]=r["institution"] or clean(org)
                if platform not in r["registries"]:
                    r["registries"].append(platform)
                if name!=r["name"]:
                    r["aliases"]=clean(r["aliases"]+" "+name,600)
                continue
        key="site-"+hashlib.sha256(host.encode()).hexdigest()[:20]
        if key in rows:
            raise ValueError("Duplicate supplement")
        rows[key]=dict(id=key,name=clean(name),institution=clean(org),country=country,url=url,registries=[platform],
                       scope=LIKELY,route=ONLY,slug="",aliases="")
        by_url[host].append(key)
    uva=named["uva"]
    matches=[r for r in rows.values() if r["url"]=="https://dataverse.lib.virginia.edu"]
    if len(matches)!=1:
        raise ValueError("Check UVA identity")
    r=matches[0]
    r["aliases"]=clean(r["name"]+" "+r["aliases"])
    del rows[r["id"]]
    r.update({k:v for k,v in uva.items() if k!="term"})
    rows[r["id"]]=r
    if not set(named).issubset(rows):
        raise ValueError("Unresolved reviewed source")
    return order(resolve(rows))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,nargs="?",help="Source CSV. Omit to reapply identifiers.json to the current directory")
    args=parser.parse_args()
    result=directory(args.input) if args.input else order(resolve({r["id"]:r for r in data()}))
    write(ROOT/"data/sources.json.gz",pack(result))
    print(len(result), Counter((r["scope"],r["route"]) for r in result))
