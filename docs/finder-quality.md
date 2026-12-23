# Finder quality checks

From a trusted source checkout, run the offline checks before changing a Finder or adding a profile.

```sh
python3 -B scripts/check_finder_collection.py --minimum 50
python3 -B -m unittest discover -s institutional-finders -p test_candidates.py
(cd addons/science-finders && python3 -B -m unittest discover)
python3 -B university/check.py
```

The collection check discovers standalone packages, builds each university and direct institutional profile in a temporary directory, and reads the exported science profile list. Each server runs over stdio. A replaced fetch function marks any attempted provider lookup as a failure, even when the server catches that error. Only use trusted checkouts. This is a test fixture, not a network sandbox.

For each implementation it checks initialization, a stable tool list, required inputs, read-only declarations, invalid calls, refusal of synthetic private search terms and recovery after errors. Each search surface is exercised independently, including the directory and the source-scoped search. A nonzero exit indicates a broken contract, incomplete build or a count below the specified floor.

The floor of 50 counts six repository Finders, the university directory, 29 university profiles, four direct profiles and 11 science adapters. The seven single-source Finders, such as GSK and the Internet Archive, bring the count to 57. CaltechDATA has two routes under one product ID. Raise the floor as new products merge. A new route still runs independently even when another implementation uses the same ID.

## Check across branches

Pass paths to one or more checkouts or source subsets. Each root must contain relevant sources, including its own generators and their inputs. Repeated products count once. Every implementation in every root must pass.

```sh
python3 -B scripts/check_finder_collection.py . ../literature --json /tmp/finders.json
```

The report includes product IDs, implementation types, versions, tool names and test totals. It excludes queries and response bodies. Run provider-specific fixtures separately for valid identifiers, citation quality, paging and cooldowns. Follow the [release gate](../analytics/RELEASE_GATE.md) for live evidence, native clients and privacy-preserving analytics. A successful offline run does not establish provider availability or release readiness.
