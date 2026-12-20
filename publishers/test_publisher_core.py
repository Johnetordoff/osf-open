import unittest
from publisher_core import prepare, PROVIDERS


class PacketTests(unittest.TestCase):
    def valid(self, provider):
        fields = {}
        for key in PROVIDERS[provider]["required"]:
            fields[key] = (["fixture"] if key in ("authors", "subjects", "file_names") else
                           "public" if key == "visibility" else "synthetic fixture")
        fields.update(rights_confirmed=True, contributors_confirmed=True, destination_confirmed=True)
        return fields

    def test_each_provider_ready_not_submitted(self):
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                out = prepare(provider, self.valid(provider))
                self.assertTrue(out["metadata_ready_for_manual_review"])
                self.assertFalse(out["submitted"])
                self.assertFalse(out["published"])
                self.assertEqual(out["provider_auth"], "not_connected")
                self.assertIsNone(out["provider_record"])

    def test_each_provider_missing(self):
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                out = prepare(provider, {})
                self.assertFalse(out["metadata_ready_for_manual_review"])
                self.assertEqual(out["missing_fields"], list(PROVIDERS[provider]["required"]))
                self.assertEqual(len(out["review_required"]), 3)

    def test_never_accept_credentials(self):
        for key in ("token", "api_key", "password", "file_contents", "publish", "url"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare("zenodo", {key: "SYNTHETIC"})

    def test_confirmation_not_coerced(self):
        with self.assertRaises(ValueError):
            prepare("zenodo", {"rights_confirmed": "yes"})
        out = prepare("zenodo", {"rights_confirmed": False})
        self.assertIn("rights_confirmed", out["review_required"])

    def test_file_path_refused(self):
        for name in ("../paper.pdf", "C:\\tmp\\paper.pdf", "a\x00.pdf"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                prepare("zenodo", {"file_names": [name]})

    def test_unsupported_provider(self):
        with self.assertRaises(ValueError):
            prepare("anything-else", {})

    def test_visibility_explicit(self):
        with self.assertRaises(ValueError):
            prepare("osf-registrations", {"visibility": "maybe"})

    def test_untrusted_shapes(self):
        for packet in ([], {"authors": "a"}, {"title": []}, {"title": " "}, {"title": "x"*16001}):
            with self.subTest(packet=str(packet)[:30]), self.assertRaises(ValueError):
                prepare("osf-preprints", packet)

if __name__ == "__main__":
    unittest.main()
