"""Offline integration discovery; no file conversion or network access."""
import json
from pathlib import Path


def load_registry():
    records = json.loads(Path(__file__).with_name("integrations.json").read_text(encoding="utf-8"))
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("Duplicate integration ID")
    return records


def candidates(extension):
    """Return planned candidates, not verified format support."""
    extension = extension.lower().lstrip(".")
    return [r for r in load_registry() if extension in r["formats"]]


if __name__ == "__main__":
    print(json.dumps(load_registry(), indent=2))
