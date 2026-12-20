"""P07, R03, R17 and R18. No connection is required."""
import hashlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openosf import utils


class Utilities(unittest.TestCase):
    def test_prefix(self):
        for name in ("osfstorage", "github", "figshare", "googledrive", "owncloud"):
            self.assertEqual(tuple(utils.split_storage(f"/{name}/a/b")), (name, "a/b"))
            self.assertEqual(tuple(utils.split_storage(name)), ("osfstorage", name))
        self.assertEqual(utils.split_storage("unknown/x", "z"), ("z", "unknown/x"))
        self.assertEqual(utils.norm_remote_path("/a//file.bin"), "a/file.bin")
        self.assertEqual(utils.norm_remote_path("."), "")
        self.assertEqual(utils.safe_remote("a/./b"), "a/b")

    def test_root_marker_is_explicit_and_preserves_path_checks(self):
        name = "/π//./café%20雪.csv"
        with self.assertRaises(ValueError):
            utils.safe_remote(name)
        self.assertEqual(utils.safe_remote(name, allow_root_marker=True), "π/café%20雪.csv")
        for invalid in ("//a", "/", ".", "../a", "/a/%252f", "/%2543%253afoo", "/%25252520",
                        *(f"/a{chr(n)}b" for n in [*range(32), 127])):
            with self.subTest(path=invalid), self.assertRaises(ValueError):
                utils.safe_remote(invalid, allow_root_marker=True)

    def test_paths(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for invalid in ("../a", "x/../x", "a\nb", "/a", "//share/b", "a\\..\\b",
                            "C:foo", "c:/path", "a/b\0c", "x/%2e%2e/y", "a%2fb", ""):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    utils.safe_local(root, invalid)
            for invalid in ("aux", "nul.bin", "con", "AUX.", "com1", "data. ", "x:stream"):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    utils.safe_local(root, invalid)
            self.assertEqual(utils.safe_local(root, "a #é%+x/雪 !"), root / "a #é%+x/雪 !")
            self.assertFalse((root / "a #é%+x").exists())

    @unittest.skipIf(os.name == "nt", "Windows symlinks depend on administrator policy")
    def test_links(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "x").symlink_to(root)
            for name in ("x/self", "x"):
                with self.assertRaises(ValueError):
                    utils.safe_local(root, name)

    def test_files(self):
        with TemporaryDirectory() as temp:
            dest = Path(temp) / "n" / "sub"
            utils.makedirs(dest)
            utils.makedirs(dest, exist_ok=True)
            with self.assertRaises(FileExistsError):
                utils.makedirs(dest)
            p = dest / "data"
            p.write_bytes(b"abc")
            for name in ("md5", "sha256"):
                self.assertEqual(utils.checksum(p, name, block_size=1),
                                 hashlib.new(name, b"abc", usedforsecurity=False).hexdigest())
            for algorithm, size in (("sha1", 8), ("md5", 0)):
                with self.assertRaises(ValueError):
                    utils.checksum(p, algorithm, size)
            with p.open("rb") as f:
                self.assertFalse(utils.file_empty(f))
                self.assertEqual(utils.get_local_file_size(f), 3)
            f = io.BytesIO(b"abc")
            for at in (0, 1, 3):
                f.seek(at)
                self.assertIs(utils.file_empty(f), at == 3)
                self.assertEqual(utils.get_local_file_size(f), 3)
                self.assertEqual(f.tell(), at)
