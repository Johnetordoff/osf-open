#!/usr/bin/env python3
"""Finder for GSK Study Register: a read-only MCP stdio server using only the Python standard library.

Public trial registrations on ClinicalTrials.gov with GSK as the lead sponsor.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from clinicaltrials import trials  # noqa: E402
from lookup import serve as serve_lookup  # noqa: E402

PROVIDER = trials(
    "GlaxoSmithKline", r"(?:GlaxoSmithKline|GSK)\b", "NCT04276233", key="gsk", name="GSK Study Register",
    searchBy="on ClinicalTrials.gov with GSK as the lead sponsor, by public keywords")


def serve():
    serve_lookup(PROVIDER, "0.1.2")


if __name__ == "__main__":
    serve()
