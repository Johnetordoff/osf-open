#!/usr/bin/env python3
"""Finder for Mendeley Data: a read-only MCP stdio server using only the Python standard library.

Public DataCite metadata only.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import datacite_provider, repository_options, serve as serve_options  # noqa: E402

PROVIDER = datacite_provider(
    key="mendeley_data", name="Mendeley Data", version="1.1.3",
    idHelp="A Mendeley Data DOI or doi.org link, including its version suffix when present. "
           "Only public DataCite metadata is available.",
    client="bl.mendeley", prefix="10.17632",
    pattern=r"10\.17632/[a-z0-9]{5,36}(?:\.[1-9][0-9]{0,6})?",
    canonical=str.lower,
    page=r"https?://data\.mendeley\.com/datasets/([a-z0-9]{5,36})(?:/([1-9][0-9]{0,6}))?/?")

def serve():
    serve_options(repository_options(PROVIDER))


if __name__ == "__main__":
    serve()
