"""Finder for arXiv: the DOI records that arXiv registers with DataCite, one for all versions of a paper."""
import re

from finder_core import FinderError, I, datacite_provider

_ID = r"(?:[0-9]{4}\.[0-9]{4,5}|[a-z-]{2,20}(?:\.[a-z]{2})?/[0-9]{7})"
_GIVEN = re.compile(r"\s*(?:arxiv:\s*|https?://arxiv\.org/(?:abs|pdf)/)?(" + _ID + r")(?:v[0-9]{1,3})?(?:\.pdf)?\s*", I)

PROVIDER = datacite_provider(
    key="arxiv", name="arXiv", client="arxiv.content", prefix="10.48550", pattern=r"10\.48550/arxiv\." + _ID,
    canonical=str.lower, idHelp="An arXiv ID such as 1706.03762, its arxiv.org link or its 10.48550 DOI.")


def normalize(rid, by_doi=PROVIDER["normalize"]):
    """Accept what people copy from arXiv. The DOI names the paper, so a version suffix is dropped."""
    if not isinstance(rid, str) or len(rid) > 320:
        raise FinderError("invalid")
    given = _GIVEN.fullmatch(rid)
    return by_doi("10.48550/arxiv." + given.group(1) if given else rid)


PROVIDER["normalize"] = normalize
