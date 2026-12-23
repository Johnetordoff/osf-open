#!/usr/bin/env python3
"""Finder for Regeneron Clinical Research: a read-only MCP stdio server using only the Python standard library.

Public trial registrations on ClinicalTrials.gov with Regeneron as the lead sponsor.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from clinicaltrials import trials  # noqa: E402
from lookup import serve as serve_lookup  # noqa: E402

PROVIDER = trials(
    "Regeneron Pharmaceuticals", r"Regeneron Pharmaceuticals\b", "NCT04981717", key="regeneron",
    name="Regeneron Clinical Research",
    searchBy="on ClinicalTrials.gov with Regeneron as the lead sponsor, by public keywords")


def serve():
    serve_lookup(PROVIDER, "0.1.0")


if __name__ == "__main__":
    serve()
