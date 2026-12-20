"""Compare an excluded public GET with the exact release artifact, entirely in memory."""
import re


def compare_asset(expected: bytes, served: bytes, *, status: int, html: bool = False) -> str:
    """Only 'exact' passes automatically. Never remove or execute injected markup."""
    if status != 200:
        return 'http'
    if not expected:
        return 'mismatch'
    if served == expected:
        return 'exact'
    if html and 0 < len(served) - len(expected) <= 8192:
        prefix, close, tail = expected.rpartition(b'</body>')
        if close and prefix and served.startswith(prefix) and served.endswith(close + tail):
            addition = served[len(prefix):-len(close + tail)]
            if re.fullmatch(rb'<script>[^<>]+</script>', addition):
                return 'review-script'
    return 'mismatch'
