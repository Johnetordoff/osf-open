"""JSON stdin/stdout bridge for a Claude skill with code execution and OSF access."""
import json
import sys
from pathlib import Path

# In the plugin this script lives beside the same server modules used locally.
if not Path(__file__).with_name("server.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import call


def run():
    raw = sys.stdin.buffer.read(65537)
    try:
        if len(raw) > 65536:
            raise ValueError()
        params = json.loads(raw)
        if not isinstance(params, dict) or set(params) != {"name", "arguments"}:
            raise ValueError()
        reply = call(params)
        if reply.get("isError"):
            print(json.dumps({"error": reply["content"][0]["text"]}))
            return 1
        print(json.dumps(reply["structuredContent"], ensure_ascii=False))
    except (ValueError, RecursionError):
        print(json.dumps({"error": "Invalid public OSF lookup."}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run())
