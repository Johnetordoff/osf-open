"""Read-only view link batches share metadata only within one operation."""
import unittest
from unittest.mock import patch

from client_tests.fixtures import API, GUID, WEB, TreeSession
from client_tests.test_models import Server, page, resource
from openosf import OSF
from openosf.exceptions import IntegrityError, PolicyError
from openosf.models import Storage


class BatchLinks(unittest.TestCase):
    def setUp(self):
        self.session = TreeSession(2)
        self.store = OSF(session=self.session).project(GUID).storage()
        self.session.calls.clear()

    def test_thousand_links_fetch_each_directory_once(self):
        session = TreeSession(10, 100)
        store = OSF(session=session).project(GUID).storage()
        paths = [f"{folder}/item{i:03d}.bin" for i in range(100) for folder in session.folders]
        expected = [f"{WEB}view/{folder}/" for _ in range(100) for folder in session.folders]
        self.assertEqual(store.view_links(paths), expected)
        self.assertEqual(len(session.calls), 14)
        pages = [f"guids/{GUID}/", f"nodes/{GUID}/", "stores/", "root/"]
        pages.extend(f"dir/{folder}/" for folder in session.folders)
        self.assertCountEqual(session.calls, [("GET", API + page) for page in pages])
        self.assertEqual(session.body_gets, 0)

    def test_storage_subclass_does_not_need_to_be_hashable(self):
        class CustomStorage(Storage):
            __hash__ = None

        store = CustomStorage(self.store.data, self.session, project_id=GUID)
        self.assertEqual(store.view_links(["d000/item.bin"] * 2), [WEB + "view/d000/"] * 2)

    def test_folder_models_are_reused_only_within_one_batch(self):
        paths = ["d001/item.bin", "d000/item.bin", "/d001/./item.bin", "d001/item.bin"]
        with patch.object(self.store, "_make", wraps=self.store._make) as make_folder:
            self.store.view_links(paths)
            self.assertEqual(make_folder.call_count, 3)
            self.store.view_links(paths)
            self.assertEqual(make_folder.call_count, 6)

    def test_equal_folder_names_in_distinct_parents_and_root_file(self):
        session = Server()
        store = OSF(session=session).project(GUID).storage()
        session.rows["ls/"] = page([resource("/readme"), resource("/a/", "folder"),
                                    resource("/b/", "folder")])
        for prefix in ("/a/", "/b/"):
            session.rows["ls" + prefix] = page([resource(prefix + "data/", "folder")])
            session.rows["ls" + prefix + "data/"] = page([resource(prefix + "data/file")])
        paths = ["a/data/file", "readme", "b/data/file", "a/data/file"]
        self.assertEqual(store.view_links(paths), [WEB + "view/" + path for path in paths])

    def test_refreshed_parent_row_is_revalidated(self):
        session = Server()
        store = OSF(session=session).project(GUID).storage()
        session.rows["ls/"] = page([resource("/data/", "folder")])
        session.rows["ls/data/"] = page([resource("/data/file")])

        def paths():
            yield "data/file"
            yield "data/file"
            session.rows["ls/"]["data"][0]["attributes"]["provider"] = "other"
            store._index(refresh=True)
            yield "data/file"

        with self.assertRaises(IntegrityError):
            store.view_links(paths())

    def test_generator_preserves_order_and_duplicates(self):
        folders = ["d001", "d000", "d001"]
        paths = (folder + "/item.bin" for folder in folders)
        self.assertEqual(self.store.view_links(paths), [f"{WEB}view/{f}/" for f in folders])
        self.assertEqual(self.session.body_gets, 0)

    def test_empty_and_scalar_inputs_do_no_io(self):
        self.assertEqual(self.store.view_links([]), [])
        for value in ("d000/item.bin", b"d000/item.bin"):
            with self.subTest(value=value), self.assertRaises((TypeError, ValueError)):
                self.store.view_links(value)
        self.assertEqual(self.session.calls, [])

    def test_fresh_metadata_after_success_and_failure(self):
        path = "d000/item.bin"
        self.assertEqual(self.store.view_links([path]), [WEB + "view/d000/"])
        del self.session.tree["d000"]["item.bin"]
        with self.assertRaises(FileNotFoundError):
            self.store.view_links(["d001/item.bin", path])
        self.session.tree["d000"]["item.bin"] = b"restored"
        self.assertEqual(self.store.view_links([path]), [WEB + "view/d000/"])
        self.assertEqual(self.session.calls.count(("GET", API + "root/")), 3)

    def test_nested_batch_does_not_discard_outer_index(self):
        path = "d000/item.bin"
        with self.store.bulk():
            self.store.resolve(path)
            with self.assertRaises(ValueError):
                self.store.view_links([path])
            self.store.resolve(path)
        self.assertEqual(len(self.session.calls), 2)

    def test_identity_change_rejects_cached_link(self):
        def paths():
            yield "d000/item.bin"
            self.session.generation = 1
            yield "d000/item.bin"

        with self.assertRaises(PolicyError):
            self.store.view_links(paths())
        self.assertEqual(self.session.body_gets, 0)
