#!/usr/bin/env python3
"""Finder for PANGAEA: a read-only MCP stdio server using only the Python standard library.

Public DataCite metadata only.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from finder_core import datacite_provider, repository_options, serve as serve_options  # noqa: E402

PROVIDER = datacite_provider(
    key="pangaea", name="PANGAEA", version="1.1.3",
    idHelp="A PANGAEA DOI or doi.org link. Only public DataCite metadata is available.",
    client="pangaea.repository", prefix="10.1594",
    pattern=r"10\.1594/pangaea\.[0-9]{1,12}",
    canonical=str.upper, title_only=True,
    page=r"https?://doi\.pangaea\.de/10\.1594/(pangaea\.[0-9]{1,12})/?")

def serve():
    serve_options(repository_options(PROVIDER))


if __name__ == "__main__":
    serve()
