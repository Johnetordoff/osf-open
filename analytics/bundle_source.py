"""Answer MCP lines for one named source of the script edition of Open Scholarship Finders, so that the live checks can reach it.

The plugin has scripts and no server. This file is for testing only and is not part of the plugin.
The key osf-study stands for the skill that reads OSF.
"""
import asyncio
import inspect
import json
from pathlib import Path
import sys

SKILLS = Path(__file__).resolve().parent.parent / "claude/open-scholarship-finders-scripts/skills"
KEY = sys.argv[1]
sys.path.insert(0, str(SKILLS / ("review-osf-study" if KEY == "osf-study" else "find-research") / "scripts"))

if KEY == "osf-study":
    import server

    def dispatch(message):
        return server.dispatch(json.dumps(message).encode())
else:
    import find
    dispatch = find.dispatcher(KEY)

loop = asyncio.new_event_loop()
for line in sys.stdin:
    message = json.loads(line)
    reply = dispatch(message)
    if inspect.isawaitable(reply):
        reply = loop.run_until_complete(reply)
    if "id" in message:
        print(json.dumps(reply), flush=True)
