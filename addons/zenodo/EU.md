# EU Open Research Repository (Zenodo public metadata)

Independent read-only profile for the EU community, CERN-managed on behalf of
the European Commission: https://zenodo.org/communities/eu/about.
It uses the official Zenodo records API documented at
https://developers.zenodo.org/#records and fixes the community filter to eu.
Each returned record must contain explicit community membership; missing
membership fails closed. This is neither a formal partnership nor EU
regulatory approval. The community's eligibility and curation conditions
apply to deposits: https://zenodo.org/communities/eu/curation-policy.

Python 3.12+ stdlib, no credentials, no new hosting or spending:

    python eu.py search --size 1
    python eu.py fetch 25233199
    python -B -m unittest -v test_eu

## Live acceptance, 2026-12-18

    python -B -c 'from eu import search,fetch; a=search(size=1)["records"][0]; b=fetch(a["id"]); assert a["id"]==b["id"] and a["doi"]==b["doi"] and b["community"]=="eu"; print(b["source"], b["doi"])'

Verified on Python 3.12.16: real EU-scoped public search and exact record fetch
both passed with explicit membership in EU, matching ID and DOI:
https://zenodo.org/records/25233199 (10.5281/zenodo.25233199),
"CONTRAST-TREC samples - PFAS in marine sediments_CEFAS".
7 offline tests separately passed.
The profile does not create deposits, grant membership, authenticate, upload
files, or prove automated sandbox publication. Zenodo authenticated-write
qualification remains gated and separate. Not yet deployed to the website or
distributed in production; qualify actual native workflows and analytics before
advertising anything beyond the exact test scope.
