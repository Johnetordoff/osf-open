"""No network. Model a valid search response with an unrelated first hit."""
import unittest
from institution_checks import exact_libradata

DOI = "10.18130/V3/TEST"
MATCH = dict(provider="uva-libradata", id="doi:" + DOI, title="Synthetic",
             source="https://doi.org/" + DOI, version="1.0")


class InstitutionChecks(unittest.TestCase):
    def test_published_version_must_match_the_expected_release(self):
        self.assertFalse(exact_libradata([dict(MATCH, version="2.0")], DOI, expected_version="1.0"))
        self.assertTrue(exact_libradata([MATCH], DOI, expected_version="1.0"))
        self.assertTrue(exact_libradata([dict(MATCH, version="2.1")], DOI, expected_version="2.1"))

    def test_ranked_or_invalid_version_cannot_verify_a_release(self):
        ranked = {key: value for key, value in MATCH.items() if key != "version"}
        self.assertFalse(exact_libradata([ranked], DOI))
        for value in (None, True, 1.0, "", "0.1", "1.0-draft", "01.0", "1.0.0"):
            self.assertFalse(exact_libradata([dict(MATCH, version=value)], DOI))
        self.assertTrue(exact_libradata([MATCH], DOI))

    def test_ranked_result_is_not_a_citation(self):
        wrong = dict(MATCH, id="doi:10.18130/V3/OTHER", source="https://doi.org/10.18130/V3/OTHER")
        self.assertFalse(exact_libradata([wrong], DOI))
        self.assertFalse(exact_libradata([dict(wrong, id=MATCH["id"])], DOI))
        self.assertFalse(exact_libradata([dict(wrong, source=MATCH["source"])], DOI))
        self.assertTrue(exact_libradata([dict(MATCH, id=MATCH["id"].lower())], DOI))

    def test_reject_incomplete_or_ambiguous_single_hit(self):
        for rows in ([], [None], [MATCH, MATCH], [dict(MATCH, title=" ")],
                     [dict(MATCH, source="https://example.org/" + DOI)],
                     [dict(MATCH, source=MATCH["source"] + "?query=1")]):
            self.assertFalse(exact_libradata(rows, DOI))
