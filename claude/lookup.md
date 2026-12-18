
## When an OSF connector is unavailable

If the account supports Python code execution and OSF network access, use the bundled script `scripts/osf.py` **relative to this skill's folder**. Pass one object on standard input. Use a JSON serializer and a subprocess argument list. Never interpolate user text into a shell command. There is no OSF token. Do not install dependencies, request broader permissions or send private inputs.

For example, with the current working directory set to the folder containing this SKILL.md file, use the following Python snippet.

```python
import json, subprocess, sys
def lookup(name, **arguments):
    params = json.dumps({"name": name, "arguments": arguments})
    output = subprocess.run([sys.executable, "scripts/osf.py"], input=params,
                            text=True, capture_output=True, timeout=30)
    return json.loads(output.stdout)

matches = lookup("osf_search", kind="preprint", query="magic tricks", limit=3)
```

Use `project`, `registration` or `preprint` for kind. Pass `identifier` instead of `query` for osf_fetch, osf_contributors, and osf_files. The identifier can be an OSF ID or clean public https://osf.io/ record URL. The listing tools support `page` and `limit` (1–10). The files tool also takes `folder_id` from a prior result. When access is unavailable or the output contains an error, report it honestly. Never substitute a remembered result for a live call.
