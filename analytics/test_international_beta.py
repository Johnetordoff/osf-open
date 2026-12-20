"""Exercise the actual extracted public distribution without network access."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_international_beta", ROOT / "scripts/build_international_beta.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class InternationalBeta(unittest.TestCase):
    def test_reproducible_archive_and_source_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second = root / "one.zip", root / "two.zip"
            builder.archive(first, "a" * 40)
            builder.archive(second, "a" * 40)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with self.assertRaises(FileExistsError):
                builder.archive(first, "b" * 40)
            with ZipFile(first) as z:
                self.assertEqual(set(z.namelist()), set(builder.FILES) | {"README.txt", "SHA256SUMS"})
                expected = {line.split("  ")[1]: line.split("  ")[0]
                            for line in z.read("SHA256SUMS").decode().splitlines()}
                for name, sha in expected.items():
                    self.assertEqual(sha, hashlib.sha256(z.read(name)).hexdigest())
                z.extractall(root / "extract")
                self.assertIn(b"PKU public network access remains disabled", z.read("README.txt"))
            spec = importlib.util.spec_from_file_location("distributed_institutions", root / "extract/institutions.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            with patch.object(module, "build_opener") as opener:
                with self.assertRaisesRegex(ValueError, "disabled"):
                    module.fetch("pku", "doi:10.18170/DVN/TEST")
                with self.assertRaisesRegex(ValueError, "disabled"):
                    module.search("pku", "public")
                for url in (module.PKU, module.PKU_FETCH):
                    with self.assertRaises(ValueError):
                        module.get(url)
                opener.assert_not_called()
            for provider, source, landing in (
                ("utokyo", "S4306402154", "https://doi.org/10.1234/FIXTURE"),
                ("kyoto", "S4306401454", "https://hdl.handle.net/2433/282298"),
            ):
                known = {"source": {"id": "https://openalex.org/" + source},
                         "landing_page_url": landing}
                record = {"id": "https://openalex.org/W1", "display_name": "Synthetic",
                          "locations": [{**known, "landing_page_url": "https://["}, known]}
                result = module.fetch(provider, "W1", transport=lambda _: record)
                self.assertEqual(result["repository_locations"][0]["repository_link"], landing)
                self.assertEqual(result["source_id"], source)
                with self.assertRaises(module.AdapterError):
                    module.fetch(provider, "W1", transport=lambda _: {**record, "id": "https://openalex.org/other/W1"})

    def test_refuse_changed_gate_shape(self):
        with self.assertRaises(ValueError):
            builder.public_institutions("changed source")
        with self.assertRaises(ValueError):
            builder.archive(Path("never-created.zip"), "main")


if __name__ == "__main__":
    unittest.main()
