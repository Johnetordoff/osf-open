#!/usr/bin/env python3
"""Run one bounded tool-calling turn against an existing loopback model.

The harness neither installs nor starts a model.  It accepts only HTTP
loopback endpoints, exposes tools from explicitly selected plugins, performs
at most the requested number of tool rounds, and records no prompt or result.
OpenAI-compatible servers and Ollama's native local chat API are supported.
"""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request

from local_gateway import server


def loopback_endpoint(value: str):
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise argparse.ArgumentTypeError("endpoint must be an HTTP loopback address")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise argparse.ArgumentTypeError("endpoint must not contain credentials, query or fragment")
    return value.rstrip("/")


def selected_tools(registry, plugins):
    chosen = []
    for entry in registry["entries"]:
        if entry["name"] in plugins or entry["pluginId"] in plugins:
            chosen.extend(server.public_definition(entry, tool) for tool in entry["tools"])
    if not chosen:
        raise ValueError("no selected local gateway plugin")
    return chosen


def post(url, payload):
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = response.read(8_000_001)
    except urllib.error.URLError as error:
        raise RuntimeError("local-model-request-failed") from error
    if len(raw) > 8_000_000:
        raise RuntimeError("local-model-output-limit")
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise RuntimeError("local-model-invalid-json") from error


def model_tools(definitions):
    return [{"type": "function", "function": {
        "name": tool["name"], "description": tool.get("description", ""),
        "parameters": tool.get("inputSchema", {"type": "object"}),
    }} for tool in definitions]


def selected_mapping(definitions):
    available = server.tool_map(server.registry())
    return {definition["name"]: available[definition["name"]]
            for definition in definitions if definition["name"] in available}


def execute_call(call, mapping):
    name = "unknown"
    try:
        name = call["function"]["name"]
        arguments = call["function"].get("arguments", {})
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
        if not isinstance(arguments, dict):
            raise TypeError
        entry, tool = mapping[name]
        return name, server.call_child(entry, tool, arguments)
    except (KeyError, TypeError, json.JSONDecodeError, RuntimeError, ValueError):
        return name if isinstance(name, str) else "unknown", {"isError": True, "content": [
            {"type": "text", "text": "Local tool call failed"}]}


def run_openai(endpoint, model, prompt, definitions, maximum):
    messages = [{"role": "user", "content": prompt}]
    mapping = selected_mapping(definitions)
    tools = model_tools(definitions)
    for _ in range(maximum + 1):
        response = post(endpoint + "/v1/chat/completions", {
            "model": model, "messages": messages, "tools": tools,
            "tool_choice": "auto", "stream": False,
        })
        try:
            message = response["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError("local-model-invalid-response") from error
        calls = message.get("tool_calls") or []
        if not calls:
            return message.get("content", "")
        messages.append(message)
        for call in calls:
            _, result = execute_call(call, mapping)
            messages.append({"role": "tool", "tool_call_id": call.get("id", ""),
                             "content": json.dumps(result, separators=(",", ":"))})
    raise RuntimeError("local-model-tool-round-limit")


def run_ollama(endpoint, model, prompt, definitions, maximum):
    messages = [{"role": "user", "content": prompt}]
    mapping = selected_mapping(definitions)
    tools = model_tools(definitions)
    for _ in range(maximum + 1):
        response = post(endpoint + "/api/chat", {
            "model": model, "messages": messages, "tools": tools, "stream": False,
        })
        try:
            message = response["message"]
            calls = message.get("tool_calls") or []
        except (KeyError, TypeError) as error:
            raise RuntimeError("local-model-invalid-response") from error
        if not calls:
            return message.get("content", "")
        messages.append(message)
        for call in calls:
            name, result = execute_call(call, mapping)
            messages.append({"role": "tool", "tool_name": name,
                             "content": json.dumps(result, separators=(",", ":"))})
    raise RuntimeError("local-model-tool-round-limit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, type=loopback_endpoint)
    parser.add_argument("--model", required=True)
    parser.add_argument("--api", choices=("openai", "ollama"), default="openai")
    parser.add_argument("--plugin", action="append", required=True)
    parser.add_argument("--max-tool-rounds", type=int, default=4, choices=range(1, 9))
    parser.add_argument("prompt")
    args = parser.parse_args()
    value = server.registry()
    definitions = selected_tools(value, set(args.plugin))
    runner = run_openai if args.api == "openai" else run_ollama
    print(runner(args.endpoint, args.model, args.prompt, definitions, args.max_tool_rounds))


if __name__ == "__main__":
    main()
