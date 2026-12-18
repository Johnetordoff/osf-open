import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import headless
from zenodo import AdapterError

class HeadlessTests(unittest.TestCase):
    def test_no_token_no_write(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(headless,"check_auth") as check, tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            with self.assertRaises(AdapterError): headless.execute_publish(path)
            check.assert_not_called()
            self.assertFalse(path.exists())

    def test_existing_receipt_blocks_new(self):
        with patch.dict(os.environ, {"ZENODO_SANDBOX_TOKEN":"fixture"}), patch.object(headless,"check_auth"), patch.object(headless,"run") as run, tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            path.write_text('{"state":"create_requested"}')
            with self.assertRaises(FileExistsError): headless.execute_publish(path)
            run.assert_not_called()

    def test_ambiguous_resume_blocks_new(self):
        with patch.dict(os.environ, {"ZENODO_SANDBOX_TOKEN":"fixture"}), patch.object(headless,"check_auth"), patch.object(headless,"run") as run, tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            path.write_text('{"state":"create_requested"}')
            with self.assertRaises(AdapterError): headless.execute_publish(path,resume=True)
            run.assert_not_called()

    def test_publish_distinct_fixture(self):
        with patch.dict(os.environ, {"ZENODO_SANDBOX_TOKEN":"fixture"}), patch.object(headless,"check_auth"), patch.object(headless,"run",return_value={"id":"42"}) as run, patch.object(headless,"public_verify",return_value={"id":"42","state":"public_file_verified"}) as verify, tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            result=headless.execute_publish(path)
            self.assertEqual(run.call_args.kwargs["title"],headless.AUTOMATED_TITLE)
            self.assertTrue(run.call_args.kwargs["publish"])
            verify.assert_called_once_with("42",headless.AUTOMATED_TITLE)
            self.assertEqual(json.loads(path.read_text()),result)

if __name__=="__main__": unittest.main()
