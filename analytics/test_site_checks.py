"""Static delivery checks use synthetic page data and make no requests."""
import unittest

from site_checks import compare_asset

PAGE = b'<!doctype html><html><body><h1>Guide</h1></body></html>'
SCRIPT = b'<script>/* synthetic host addition */</script>'


def insert(content):
    return PAGE.replace(b'</body>', content + b'</body>')


class DeliveryTests(unittest.TestCase):
    def test_trailing_script_requires_review(self):
        self.assertEqual(compare_asset(PAGE, insert(SCRIPT), status=200, html=True), 'review-script')
        self.assertEqual(compare_asset(PAGE, PAGE, status=200, html=True), 'exact')

    def test_changed_document_or_extra_markup_is_still_a_mismatch(self):
        for data in (insert(SCRIPT).replace(b'Guide', b'Other'), insert(SCRIPT)[:-1],
                     insert(SCRIPT * 2), insert(b'<iframe></iframe>'), SCRIPT, b''):
            with self.subTest(length=len(data)):
                self.assertEqual(compare_asset(PAGE, data, status=200, html=True), 'mismatch')

    def test_assets_require_exact_bytes_and_successful_http(self):
        self.assertEqual(compare_asset(PAGE, insert(SCRIPT), status=200), 'mismatch')
        self.assertEqual(compare_asset(b'', b'', status=200), 'mismatch')
        self.assertEqual(compare_asset(PAGE, PAGE, status=429, html=True), 'http')
        self.assertEqual(compare_asset(b'fixture', b'fixture', status=200), 'exact')
