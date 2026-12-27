# Contribute to Study Ledger

Anyone can propose a change through a [public issue](https://github.com/Johnetordoff/osf-open/issues) or pull request. Useful contributions include accessibility tests, translations, real client compatibility reports and synthetic examples of missing study evidence.

Run these checks from the repository root with Python 3.12+ and Node 24.

```sh
python3 -m unittest discover -s tests -v
node --test chatgpt/worker.test.mjs
python3 ../scripts/build_worker.py --study-ledger
```

Keep the two implementations aligned with `tools.json`. Test incorrect IDs, withdrawn or truncated records, and missing linkage. Preserve public-only GET requests, bounded input, fixed upstream hosts, source citations and clear failure states. Document any new data flows. Use synthetic test data. Keep access tokens, private research, user logs and unpublished manuscripts out of public reports.

The code uses the [MIT license](LICENSE). Cite and respect licenses on research materials separately.
