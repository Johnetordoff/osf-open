"""No network. Model a valid search response with an unrelated first hit."""
import unittest
from institution_checks import exact_libradata

DOI = "10.18130/V3/TEST"
MATCH = dict(provider="uva-libradata", id="doi:" + DOI, title="Synthetic",
             source="https://doi.org/" + DOI)


class InstitutionChecks(unittest.TestCase):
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
