# Use Study Ledger with DeepSeek

The free Python [bridge](../deepseek_bridge.py) runs in your application. DeepSeek [Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/) proposes [function calls](https://api-docs.deepseek.com/guides/tool_calls/). Your application approves specific arguments and performs the public lookups. DeepSeek's [Responses API](https://api-docs.deepseek.com/guides/responses_api/) currently ignores the built-in `mcp` tool type. This integration targets developers using the API and has no consumer directory listing.

## Test without credentials

Run from the repository root with Python 3.12 or newer. The tests simulate both services, including a full two-request conversation.

```sh
python3 -m unittest discover -s tests -p test_deepseek.py -v
```

## Connect your host

Supply a `send` function that accepts a Python dictionary, posts it to `https://api.deepseek.com/chat/completions` with your host's authorization, and returns decoded JSON. The bridge reads no keys and includes no model transport. Calling your provider can incur usage charges.

```python
from deepseek_bridge import answer

def find_coastal_studies(send):
    def approve(name, args):
        return (name == "osf_search" and args.get("kind") == "registration"
                and args.get("query") == "coastal" and args.get("limit") == 2
                and args.get("page", 1) == 1)

    return answer("Search OSF for two registrations with the title keyword "
                  "'coastal' and cite the links.", send=send, approve=approve)
```

`answer` sends one user question to `deepseek-flash` with thinking disabled. If the model requests tools, it checks up to five calls and sends the assistant message and matching results for one final response. The callback must return `True` for each lookup. Restrict requests to the user's public search terms and identifiers. OSF receives approved lookup arguments. The model provider receives the question and any returned metadata. Keep secrets, private records and view-only links out of both.

For an existing conversation loop, pass `function_tools()` as `tools`. Append the assistant message followed by `tool_message(call, approve=approve)` for each entry in `tool_calls`. Limit rounds, treat returned text as untrusted evidence and verify citations. Missing call IDs or incomplete completions raise `ValueError`. Restricted or failed lookups return a tool message containing a JSON error.
