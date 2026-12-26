#!/usr/bin/env python3
"""Preview, apply or undo changes to a local JSON metadata draft. Offline; never contacts OSF."""
import json, os, sys, tempfile
from pathlib import Path

def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict): raise ValueError(f"{path} must hold one JSON object")
    return data

def save(path, data):
    path = Path(path).resolve()
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".edit-")
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

def main(argv):
    if len(argv) < 2 or argv[0] not in ("preview", "apply", "undo") or len(argv) != (2 if argv[0] == "undo" else 3):
        print("usage: edit_draft.py preview|apply DRAFT CHANGES, or undo DRAFT", file=sys.stderr); return 2
    mode, draft = argv[0], argv[1]
    log = draft + ".history.json"
    try:
        now = load(draft)
        history = json.loads(Path(log).read_text(encoding="utf-8")) if Path(log).exists() else []
        if mode == "undo":
            if not history: print(json.dumps({"status": "nothing to undo"})); return 1
            save(draft, history.pop()); save(log, history)
            print(json.dumps({"status": "undone", "undo_steps_left": len(history)})); return 0
        new = load(argv[2])
        diff = [{"field": k, "before": now.get(k), "after": v, "new_field": k not in now} for k, v in new.items() if k not in now or now[k] != v]
        if mode == "apply" and diff:
            save(log, history + [now]); save(draft, {**now, **new})
        print(json.dumps({"status": "applied locally" if mode == "apply" and diff else "no change" if not diff else "preview only", "osf_changed": False, "changes": diff}, indent=2, ensure_ascii=False)); return 0
    except (OSError, ValueError) as e:
        print(json.dumps({"error": str(e)})); return 2

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
