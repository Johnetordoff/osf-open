"""AACR Project GENIE: PubMed articles that name the project, read the way the Monell Finder reads its own."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("genie_articles", Path(__file__).with_name("monell.py"))
articles = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(articles)
articles.SCOPE = ' AND "Project GENIE" AND SRC:MED'  # This copy of the module is not shared.

PROVIDER = dict(articles.PROVIDER, key="genie", name="AACR Project GENIE",
                searchBy="in PubMed articles that name Project GENIE. Every keyword must match",
                idHelp="Use the PubMed ID or PubMed link of an article that names Project GENIE.")
