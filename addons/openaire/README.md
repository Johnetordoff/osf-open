# OpenAIRE Graph R0.1 (public metadata)

Independent read-only research-product search and fetch using the stable v3
parameter-based API. The European OpenAIRE Graph aggregates international
scholarly metadata. This is not OpenAIRE approval, EOSC membership, or proof of
EU regulatory compliance.

Python 3.12+ standard library; no credentials, new hosting, paid APIs, or
additional dependencies.

    python openaire.py search "open science" --size 1
    python openaire.py fetch doi_dedup___::3a71df17fdc2e73e23df21a657b9df37
    python -B -m unittest -v test_openaire

API documentation:
https://graph.openaire.eu/docs/apis/graph-api/
Terms: https://graph.openaire.eu/docs/apis/terms/
OpenAIRE Graph metadata is CC BY; attribute OpenAIRE. Terms describe an
anonymous limit of 60 requests/hour; use small, user-initiated queries and
respect rate limits. No redirects or automatic retries, fixed GET-only
endpoint, bounded responses, public inputs only. Result source URLs point to
the exact public API entity; DOI links point to corresponding source records.
No author lookup, private records, deposits, file access, or authenticated
workflows are implemented. v3 is stable; v4 is beta and not used here.

## Live acceptance, 2026-12-18

Run a real search for one public result, then fetch the exact returned Graph ID
and verify matching title, ID and DOI:

    python -B -c 'from openaire import search,fetch; a=search("open science",size=1)["records"][0]; b=fetch(a["id"]); assert a["id"]==b["id"] and a["title"]==b["title"] and b["dois"]; print(b["source"],b["doi_links"])'

Verified on Python 3.12.16: both requests succeeded, one search and one fetch,
ID doi_dedup___::3a71df17fdc2e73e23df21a657b9df37, matched title
"Introduction To Open Science: AREN Open Science Bridges Initiative",
DOIs 10.5281/zenodo.13856043 and 10.5281/zenodo.13856044.
9 offline tests passed separately. No credentials were used. The prototype
has not been integrated into the site/app, packaged for an AI host, or approved
for production release; qualify those workflows and analytics separately.
