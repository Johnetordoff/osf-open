"""Directory lookup must validate the entire listing before caching a result."""
import unittest

from client_tests.test_models import Server, page, resource
from openosf.api import OSF
from openosf.exceptions import IntegrityError


class DirectoryIndex(unittest.TestCase):
    def setUp(self):
        self.mock = Server()
        self.store = OSF(session=self.mock).project("abc12").storage()
        self.mock.calls.clear()

    def test_first_match_still_checks_later_pages(self):
        first = resource("/target")
        self.mock.rows["ls/"] = page([first], "tail")
        for case, row in (
            ("duplicate name", dict(first, id="another-id")),
            ("duplicate ID", dict(resource("/other"), id=first["id"])),
            ("non-object row", []),
            ("non-object attributes", {"id": "other", "attributes": []}),
            ("unknown kind", resource("/other", "unknown")),
        ):
            with self.subTest(case=case):
                self.mock.rows["tail"] = page([row])
                with self.assertRaises(IntegrityError):
                    self.store.resolve("target")

    def test_unsafe_sibling_names_fail_even_after_match(self):
        sibling = resource("/other")
        self.mock.rows["ls/"] = page([resource("/target"), sibling])
        for name in (None, 3, "", ".", "..", "a/b", "a\\b", "a\x00", "a\x1f", "a\x7f"):
            with self.subTest(name=name):
                sibling["attributes"]["name"] = name
                with self.assertRaises(ValueError):
                    self.store.resolve("target")

    def test_unicode_and_punctuation_preserve_listing_order(self):
        names = ["d000", "分析", "a.b-c_2", ".résumé", "x\u00a0y"]
        self.mock.rows["ls/"] = page([resource("/" + name) for name in names])
        self.assertEqual([f.name for f in self.store.files], names[::-1])

    def test_failed_refresh_discards_stale_and_partial_results(self):
        self.mock.rows["ls/"] = page([resource("/old")])
        with self.store.bulk():
            self.assertEqual(self.store.resolve("old").name, "old")
            self.mock.rows["ls/"] = dict(page([resource("/partial")], "tail"), meta={"total": 2})
            self.mock.rows["tail"] = page([])
            with self.assertRaises(IntegrityError):
                self.store._index(refresh=True)
            self.mock.rows["ls/"] = page([resource("/new")])
            self.assertEqual([f.name for f in self.store.files], ["new"])
            self.assertEqual(self.store.resolve("new").name, "new")
        self.assertEqual(self.mock.calls, [("GET", url) for url in ("ls/", "ls/", "tail", "ls/")])

    def test_pagination_allows_query_changes_only_within_collection(self):
        url = "https://api.osf.invalid/files/"
        self.store._files_url = url
        self.mock.rows[url] = page([], url + "?page=2")
        self.mock.rows[url + "?page=2"] = page([resource("/target")])
        self.assertEqual(self.store.resolve("target").name, "target")
        self.mock.calls.clear()
        self.mock.rows[url] = page([resource("/target")], url + "elsewhere/")
        with self.assertRaises(IntegrityError):
            self.store.resolve("target")
        self.assertEqual(self.mock.calls, [("GET", url)])

    def test_view_url_rejects_invalid_characters_before_parsing(self):
        self.mock.rows["ls/"] = page([resource("/target")])
        entry = self.store.resolve("target")
        for character in [*(chr(c) for c in range(33)), "\\", "\x7f"]:
            with self.subTest(character=character):
                entry._html_url = "https://osf.invalid/a" + character + "b"
                with self.assertRaises(IntegrityError):
                    _ = entry.html_url
        entry._html_url = "https://osf.invalid/résultats/測定/"
        self.assertEqual(entry.html_url, entry._html_url)

    def test_listing_suppresses_unicode_whitespace_and_private_links(self):
        from openosf.cli import _safe_url

        for char in (" ", "\t", "\r", "\n", "\x85", "\u00a0", "\u2007", "\u2028", "\u3000"):
            self.assertIsNone(_safe_url(f"https://osf.invalid/view/a{char}b"))
        for suffix in ("?query", "#fragment", "\\path"):
            self.assertIsNone(_safe_url("https://osf.invalid/abc" + suffix))
        url = "https://osf.invalid/測定/a%20b"
        self.assertEqual(_safe_url(url), url)


if __name__ == "__main__":
    unittest.main()
