"""Answer MCP lines for one named source of Open Scholarship Finders, so that the live checks can reach it.

The plugin has scripts and no server. This file is for testing only and is not part of the plugin.
"""
import asyncio
import inspect
import json
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/open-scholarship-finders/skills/find-research/scripts"
sys.path.insert(0, str(SCRIPTS))
import find  # noqa: E402

dispatch = find.dispatcher(sys.argv[1])
loop = asyncio.new_event_loop()
for line in sys.stdin:
    message = json.loads(line)
    reply = dispatch(message)
    if inspect.isawaitable(reply):
        reply = loop.run_until_complete(reply)
    if "id" in message:
        print(json.dumps(reply), flush=True)
