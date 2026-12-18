# OSF Open independent add-ons: Zenodo R0.1
Public metadata only. This is a separate prototype, not a native COS add-on, marketplace listing, or production modification to Study Ledger. No tokens, file transfer, deposit, private OSF access, or publication. Provider documentation: https://developers.zenodo.org/ and OSF transition: https://help.osf.io/article/728-add-ons.

Run with Python 3.12+ standard library:
```sh
python zenodo.py search "open science" --size 5
python zenodo.py fetch 1234
python -m unittest -v test_zenodo
```
The numeric ID in the example is illustrative, not a verified live record. Return canonical source, title, DOI, date and creators. Fixed HTTPS host, GET only, pagination limits, response bound, no automatic redirect or retry. Errors are surfaced instead of fabricating results. Public keywords only.

Next: bounded live anonymous test, stable DOI/OSF link verification, shared adapter manifest and workflow dry-run contract. Then integrate a reviewed tool into existing CLI/MCP packaging. For write actions require provider sandbox, scoped auth, explicit action review and separate acceptance. Never use this adapter for credentials or private data. See issue #2.

Offline verification: Python 3.12.16, 9/9 deterministic tests passed on 18 Dec 2026 in isolated Linux; live calls not yet verified.
