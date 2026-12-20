# Check a known R1 record

Use Python 3.8 or later. No packages, credentials or setup are needed. From this directory, run a single live check for Cornell or a short comparison.

```sh
python3 check-r1.py 019
python3 check-r1.py 019 045 --language ar --target zh
```

Use one to four distinct three-digit campus keys, 001 through 187. The interface and translation options accept en, es, fr, ru, zh and ar. The default is an English interface and a Spanish translation handoff.

Each campus makes three sequential, read-only calls to the public combined Finder. It reads the example, searches DataCite affiliations and verifies the expected record and original citation in the translation handoff. A pass shows that one record worked. It does not verify repository completeness or the quality of a translation.

Calls are tagged as QA. Output contains only the campus key, result, reason, languages and UTC time. The first error stops the run. Exit codes are 0 for success, 1 for a check or network failure, 2 for invalid input and 3 for provider cooldown. Never loop on failures. If the sample has moved out of the first four results, check the example before treating this as an outage.

Run the isolated tests with `python3 -B test-check-r1.py`.
