"""CLI contract tests. Temporary files, no credentials or network needed."""
from contextlib import chdir, nullcontext, redirect_stdout, redirect_stderr
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from openosf import cli, __version__
from openosf.exceptions import UnauthorizedException


class CLI(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.ctor = self.enterContext(patch.object(cli, 'OSF'))
        self.client = self.ctor.return_value
        self.client.session.close = Mock()
        self.payload = b'abc\0xyz'
        self.file = SimpleNamespace(
            id='f1', path='/d/a.bin', name='a.bin', size=len(self.payload),
            hashes={'sha256': sha256(self.payload).hexdigest()}, guid='fil01',
            download='https://osf.io/fil01/download/', html_url='https://osf.io/fil01/',
            write_to=Mock(side_effect=lambda fp: fp.write(self.payload)), remove=Mock())
        self.store = SimpleNamespace(name='osfstorage', provider='osfstorage',
                                     files=[self.file], resolve=Mock(return_value=self.file),
                                     create_file=Mock(), bulk=nullcontext, last_action='created')
        self.project = SimpleNamespace(id='abc12', storages=[self.store],
                                       storage=Mock(return_value=self.store), children=[])
        self.client.project.return_value = self.project

    def invoke(self, *args, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(list(args), prog='osf')
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, expect, (out.getvalue(), err.getvalue()))
        return out.getvalue(), err.getvalue()

    def test_A01_A02_help_and_usage(self):
        self.assertEqual(self.invoke('-v')[0], f'osf {__version__}\n')
        self.assertIn('usage: osf', self.invoke()[0])
        for verb in ['list', 'ls', 'geturl', 'fetch', 'clone', 'upload', 'remove', 'rm', 'init']:
            self.assertIn('usage: osf', self.invoke(verb, '-h')[0])
        for args in [('unknown',), ('fetch',), ('upload', 'source'), ('rm',)]:
            self.assertIn('usage:', self.invoke(*args, expect=2)[1])
        self.ctor.assert_not_called()

    def test_A03_init_keeps_token_and_existing_config(self):
        conf = Path('.osfcli.config')
        conf.write_text('[osf]\nproject=abc12\ntoken=opaque%23\n[other]\nkey=value\n')
        with patch('builtins.input', side_effect=['new', '']):
            outputs = self.invoke('init')
        self.assertNotIn('opaque', str(outputs))
        self.assertIn('key', conf.read_text())
        self.assertEqual(cli.config_from_file(),
                         {'username':'new','project':'abc12','token':'opaque%23'})
        if os.name == 'posix':
            self.assertEqual(conf.stat().st_mode & 0o777, 0o600)

    def test_A04_O08_precedence_and_profile_isolation(self):
        Path('.osfcli.config').write_text('[osf]\nusername=user\nproject=abc12\ntoken=file\n')
        os.environ.update(OSF_PROJECT='def12', OSF_TOKEN='prod', OPENOSF_TEST_TOKEN='test')
        c = {}
        self.assertIs(c, cli.config_from_env(c))
        self.invoke('-p', 'ghi12', 'ls')
        self.assertEqual(self.ctor.call_args.kwargs['token'], 'prod')
        self.client.project.assert_called_with('ghi12')
        self.invoke('--profile', 'test', '-p', 'abc12', 'ls')
        self.assertEqual(self.ctor.call_args.kwargs['token'], 'test')
        self.invoke('--profile', 'uat1', '-p', 'abc12', 'ls')
        self.assertIsNone(self.ctor.call_args.kwargs['token'])
        self.invoke('--profile', 'test', 'ls', expect=1)

    def test_A05_A06_no_prompt_no_leaks(self):
        self.invoke('list', expect=1)
        with patch('getpass.getpass') as prompt:
            self.invoke('-u', 'alice', '-p', 'abc12', 'ls', expect=1)
            prompt.assert_not_called()
        Path('.osfcli.config').write_text('[osf]\nsecret payload\n')
        self.assertNotIn('payload', str(self.invoke('ls', expect=1)))
        self.ctor.assert_not_called()

    def test_A07_O01_unauthorized(self):
        self.project.storage.side_effect = UnauthorizedException()
        args = ["-p", "abc12", "--provider", "osfstorage", "clone"]
        self.assertIn("Not authorized", self.invoke(*args, expect=1)[1])
        self.client.project.side_effect = UnauthorizedException()
        self.assertIn('authorized', self.invoke('-p', 'abc12', 'ls', expect=1)[1])
        with self.assertRaises(SystemExit):
            cli.might_need_auth(self.client.project)(SimpleNamespace())

    def test_A09_R01_R02_R09_listing_and_url(self):
        self.assertEqual(self.invoke('-p','abc12','list')[0], 'osfstorage/d/a.bin\n')
        self.assertEqual(self.invoke('-p','abc12','ls','-l')[0].strip(),
                         'osfstorage/d/a.bin,fil01,https://osf.io/fil01/download/')
        self.file.download += '?secret=value'
        self.assertNotIn('secret', self.invoke('-p','abc12','ls','-l')[0])
        self.assertEqual(self.invoke('-p','abc12','geturl','d/a.bin')[0], self.file.html_url+'\n')
        self.file.write_to.assert_not_called()
        obj = json.loads(self.invoke('-p','abc12','--json','geturl','d/a.bin')[0])
        self.assertEqual(obj['url'],self.file.html_url)
        self.assertEqual(obj['schema'],1)

    def test_batch_geturl_checks_all_links_and_respects_explicit_provider(self):
        self.store.view_links = Mock(return_value=[self.file.html_url, "https://osf.io/b?private"])
        out, err = self.invoke("-p", "abc12", "--provider", "osfstorage", "geturl",
                               "github/data.csv", "d/a.bin", expect=1)
        self.assertEqual(out, "")
        self.assertNotIn("private", err)
        self.project.storage.assert_called_once_with("osfstorage")
        self.store.view_links.assert_called_once_with(["github/data.csv", "d/a.bin"])

    def test_listing_only_reads_fields_needed_for_the_output(self):
        self.project.storages.insert(0, SimpleNamespace(name=None, files=[]))
        self.file.path = "/résultats/./雪.csv"
        name = "osfstorage/résultats/雪.csv"
        self.store.files = [SimpleNamespace(path=self.file.path)]
        self.assertEqual(self.invoke("-p", "abc12", "ls")[0], name + "\n")

        self.file.download += "?token=hidden"
        self.store.files = [self.file]
        with patch.object(cli, "_safe_url", wraps=cli._safe_url) as checked:
            self.assertEqual(self.invoke("-p", "abc12", "ls", "-l")[0], name + ",fil01,\n")
            checked.assert_called_once_with(self.file.download)
        row = json.loads(self.invoke("--json", "-p", "abc12", "list", "--long")[0])
        self.assertEqual(row, dict(schema=1, action="listed", path=name,
                                   guid="fil01", size=len(self.payload), download=None))

    def test_listing_rejects_unsafe_names_in_each_mode(self):
        for path in ("/", "//share/x", "/folder/%252e%252e/x", "/a%2fb", "/x%7f"):
            self.file.path = path
            for args in (("ls",), ("ls", "-l"), ("--json", "list")):
                with self.subTest(path=path, args=args):
                    self.assertFalse(self.invoke("-p", "abc12", *args, expect=1)[0])

    def test_R03_R04_R07_R08_D01_fetch(self):
        self.invoke('-p','abc12','fetch','github/d/a.bin')
        self.project.storage.assert_called_with('github')
        self.store.resolve.assert_called_with('d/a.bin')
        self.assertEqual(Path('a.bin').read_bytes(),self.payload)
        self.invoke('-p','abc12','fetch','d/a.bin',expect=1)
        self.invoke('-p','abc12','fetch','-U','d/a.bin')
        self.assertEqual(self.file.write_to.call_count,1)
        self.invoke('-p','abc12','fetch','-f','-U','d/a.bin')
        self.assertEqual(self.file.write_to.call_count,2)
        self.invoke('-p','abc12','--provider','osfstorage','fetch','github/a.bin','foo bar/b')
        self.project.storage.assert_called_with('osfstorage')
        self.store.resolve.assert_called_with('github/a.bin')
        self.assertEqual(Path('foo bar/b').read_bytes(),self.payload)

    def test_F04_F07_R10_failures_preserve_destination(self):
        dest = Path('local')
        dest.write_bytes(b'prior')
        self.file.write_to.side_effect = lambda fp: fp.write(b'wrong')
        self.invoke('-p','abc12','fetch','-f','d/a.bin','local', expect=1)
        self.assertEqual(dest.read_bytes(),b'prior')
        self.assertEqual(list(Path('.').iterdir()),[dest])
        self.file.write_to.side_effect = KeyboardInterrupt
        self.invoke('-p','abc12','fetch','-f','d/a.bin','local', expect=130)
        self.assertEqual(dest.read_bytes(),b'prior')
        self.assertEqual(list(Path('.').iterdir()),[dest])
        self.store.resolve.side_effect = FileNotFoundError('missing')
        self.invoke('-p','abc12','fetch','missing',expect=1)
        self.assertFalse(Path('missing').exists())

    def test_R05_R06_R14_R20_clone(self):
        self.invoke('-p','abc12','clone')
        self.invoke('-p','abc12','clone','-U')
        self.assertEqual(self.file.write_to.call_count,1)
        self.assertEqual(Path('abc12/osfstorage/d/a.bin').read_bytes(),self.payload)
        child = SimpleNamespace(id='other',children=[self.project],storages=[self.store])
        self.project.children=[child]
        self.invoke('-p','abc12','clone','--components','--manifest','out')
        for node in ('abc12','other'):
            self.assertEqual((Path('out')/node/'osfstorage/d/a.bin').read_bytes(),self.payload)
        md = Path('out/.openosf-manifest.jsonl').read_text()
        self.assertIn(sha256(self.payload).hexdigest(),md)

    def test_json_clone_reports_complete_only_after_manifest_commit(self):
        args = ["-p", "abc12", "--json", "--quiet", "clone", "-U", "--manifest", "root"]
        self.invoke(*args)
        manifest = Path("root/.openosf-manifest.jsonl")
        prior = manifest.read_bytes()
        # The matching file is skipped, so only the manifest is staged.
        for operation in ("fsync", "replace"):
            with self.subTest(operation=operation), patch.object(
                    os, operation, side_effect=OSError("manifest commit failed")):
                out, err = self.invoke(*args, expect=1)
                self.assertEqual([json.loads(x)["action"] for x in out.splitlines()], ["skipped"])
                self.assertEqual(json.loads(err)["action"], "error")
                self.assertEqual(manifest.read_bytes(), prior)
        out, err = self.invoke(*args)
        self.assertFalse(err)
        events = list(map(json.loads, out.splitlines()))
        self.assertEqual([event["action"] for event in events], ["skipped", "complete"])
        self.assertEqual(events[-1], json.loads(manifest.read_text().splitlines()[-1]))

    def test_R17_R18_unsafe_paths(self):
        self.file.path='/../escape'
        self.invoke('-p','abc12','clone','root',expect=1)
        self.assertFalse(Path('root/escape').exists())
        self.assertFalse(Path('escape').exists())
        if os.name == 'posix':
            Path('outside').mkdir()
            Path('link').symlink_to('outside',target_is_directory=True)
            self.invoke('-p','abc12','fetch','-f','d/a.bin','link/a',expect=1)
            self.assertFalse(Path('outside/a').exists())

    def test_W08_W09_W10_guard_and_upload_semantics(self):
        os.environ['OSF_TOKEN']='test'
        args=['-p','abc12']
        self.invoke(*args,'rm','d/a.bin',expect=1)
        self.file.remove.assert_not_called()
        args.append('--allow-write')
        self.invoke(*args,'rm','d/a.bin')
        self.file.remove.assert_called_once_with()
        Path('foo/foobar').mkdir(parents=True)
        Path('foo/foobar/f').write_bytes(b'')
        for src,want in [('foo','bar/foo/foobar/f'),('foo/','bar/foobar/f')]:
            self.invoke(*args,'upload','-r','-U',src,'bar')
            self.assertEqual(self.store.create_file.call_args.args[0],want)
            self.assertTrue(self.store.create_file.call_args.kwargs['update'])
        self.invoke(*args,'upload','-r','foo/foobar/f','bar',expect=1)

    def test_R19_supplement(self):
        self.project.attributes={'title':'Sample'}
        self.project.wikis=[{'id':'wiki1','attributes':{'name':'Overview'}}]
        self.project.logs=[{'id':'log1','links':{'self':'https://example.org/?token=secret'}}]
        self.project.wiki_versions=lambda wiki: [{'id':'1'}]
        self.project.wiki_content=lambda wiki,version=None: b'old' if version else b'now'
        self.invoke('-p','abc12','clone','--supplement')
        base = Path('abc12/.openosf-record')
        self.assertIn('Sample',(base/'metadata.json').read_text())
        self.assertNotIn('secret',(base/'logs.jsonl').read_text())
        self.assertEqual((base/'wikis/wiki1/current.md').read_text(),'now')
        self.assertEqual((base/'wikis/wiki1/versions/1.md').read_text(),'old')

    def test_supplement_upload_requires_opt_in_with_or_without_manifest(self):
        self.project.attributes = {"title": "Sample"}
        self.project.wikis = [{"id": "wiki1"}]
        self.project.logs = [{"id": "log1"}]
        self.project.wiki_versions = lambda wiki: [{"id": "1"}]
        self.project.wiki_content = lambda wiki, version=None: b"history"
        os.environ["OSF_TOKEN"] = "test"
        for manifest in (False, True):
            with self.subTest(manifest=manifest):
                root = "journal/" if manifest else "plain/"
                flags = ["--manifest"] if manifest else []
                self.invoke("-p", "abc12", "clone", "--supplement", *flags, root)
                args = ["upload", "-r", root, "out"]
                if manifest:
                    # Opting in to supplements never permits uploading the manifest.
                    self.invoke(*args, "--include-supplement", "--dry-run", expect=1)
                    args += ["--exclude", ".openosf-manifest.jsonl"]
                out, _ = self.invoke(*args, "--dry-run")
                self.assertEqual(out, "osfstorage/out/osfstorage/d/a.bin\t7\n")
                self.store.create_file.reset_mock()
                self.invoke("-p", "def12", "--allow-write", *args)
                self.assertEqual([c.args[0] for c in self.store.create_file.call_args_list],
                                 ["out/osfstorage/d/a.bin"])
                out, _ = self.invoke(*args, "--dry-run", "--include-supplement")
                self.assertEqual(out.count("/.openosf-record/"), 6)
                self.assertIn("wikis/wiki1/versions/1.md", out)

    def test_nested_supplement_and_explicit_sources(self):
        base = Path("copy/child/.OPENOSF-RECORD/wikis")
        base.mkdir(parents=True)
        wiki = base / "current.md"
        wiki.write_bytes(b"history")
        Path("copy/child/.note").write_bytes(b"ok")
        out, _ = self.invoke("upload", "--dry-run", "-r", "copy/", "out")
        self.assertEqual(out, "osfstorage/out/child/.note\t2\n")
        for source in (["-r", str(base.parent)], ["-r", str(base)], [str(wiki)]):
            out, err = self.invoke("upload", "--dry-run", *source, "out", expect=1)
            self.assertIn("--include-supplement", err)
            self.assertEqual(out, "")
            self.invoke("upload", "--dry-run", "--include-supplement", *source, "out")
        with chdir(base):
            self.invoke("upload", "--dry-run", "current.md", "out", expect=1)
        self.ctor.assert_not_called()

    def test_A08_F10_alias_and_explicit_config(self):
        Path("team.ini").write_text("[osf]\nproject=other\n[projects]\nstudy=abc12\n")
        self.invoke("--config", "team.ini", "--alias", "study", "--trust-env", "ls")
        self.client.project.assert_called_once_with("abc12")
        self.assertTrue(self.ctor.call_args.kwargs["trust_env"])
        self.invoke("--config", "absent", "ls", expect=1)
        self.invoke("--profile", "uat1", "--alias", "study", "ls", expect=1)
        self.invoke("--config", "team.ini", "--alias", "missing", "ls", expect=1)
        self.assertEqual(self.ctor.call_count, 1)

    def test_alias_requires_explicit_project_even_with_config_defaults(self):
        Path("team.ini").write_text(
            "[DEFAULT]\nlegacy=abc12\nshared=old12\nproject=def12\n"
            "[osf]\n[projects]\nshared=new12\n")
        args = ["--config", "team.ini"]
        self.invoke(*args, "--alias", "legacy", "ls", expect=1)
        self.ctor.assert_not_called()
        self.invoke(*args, "--alias", "SHARED", "ls")
        self.client.project.assert_called_once_with("new12")
        self.invoke(*args, "ls")
        self.client.project.assert_called_with("def12")

    def test_R15_select_folder(self):
        from client_tests.fixtures import TreeSession, API, GUID
        from openosf import OSF
        session = TreeSession(100, 3)
        self.ctor.return_value = OSF(session=session)
        self.invoke("-p", GUID, "clone", "--folder", "d012", "--include", "*001.bin", "selected")
        self.assertEqual([url for _, url in session.calls if url.startswith(API + "dir/")],
                         [API + "dir/d012/"])
        self.assertEqual(list(Path("selected").rglob("*.bin")),
                         [Path("selected/osfstorage/d012/item001.bin")])

    def test_R20_F06_F08_offline_manifest_and_failure(self):
        self.invoke("-p", "abc12", "clone", "--manifest", "root")
        self.ctor.reset_mock()
        out, _ = self.invoke("clone", "--verify-manifest", "root")
        self.assertIn("Verified 1", out)
        Path("root/osfstorage/d/a.bin").write_bytes(b"tampered")
        self.invoke("clone", "--verify-manifest", "root", expect=1)
        self.ctor.assert_not_called()
        self.file.write_to.side_effect = OSError("write failed")
        self.store.files.append(self.file)  # Duplicate path after the first failed write.
        self.invoke("-p", "abc12", "clone", "--manifest", "root", expect=1)
        self.invoke("clone", "--verify-manifest", "root", expect=1)
        rows = list(map(json.loads, Path("root/.openosf-manifest.jsonl").read_text().splitlines()))
        self.assertEqual([row["action"] for row in rows], ["failed", "failed", "incomplete"])
        self.assertEqual(rows[-1]["failures"], 2)

    def test_manifest_rejects_repeated_paths_and_inconsistent_sizes(self):
        other = SimpleNamespace(**vars(self.file))
        other.id, other.path = "f2", "/d/b.bin"
        self.store.files.append(other)
        self.invoke("-p", "abc12", "clone", "--manifest", "root")
        self.ctor.reset_mock()
        verify = ["clone", "--verify-manifest", "root"]
        self.assertIn("Verified 2", self.invoke(*verify)[0])
        manifest = Path("root/.openosf-manifest.jsonl")
        first, second, end = map(json.loads, manifest.read_text().splitlines())
        for label, rows in (
            ("row size", [first, dict(second, size=0), end]),
            ("byte total", [first, second, dict(end, bytes=0)]),
            ("failed transfer", [first, second, dict(end, failures=1)]),
        ):
            with self.subTest(label=label):
                manifest.write_text("".join(json.dumps(row) + "\n" for row in rows))
                self.invoke(*verify, expect=1)

        (manifest.parent / second["path"]).unlink()
        for path in (first["path"], "./" + first["path"], first["path"].upper()):
            with self.subTest(path=path):
                rows = [first, dict(second, path=path), end]
                manifest.write_text("".join(json.dumps(row) + "\n" for row in rows))
                self.assertIn("Duplicate manifest path", self.invoke(*verify, expect=1)[1])
        self.ctor.assert_not_called()

    def test_W14_private_transfer_artifacts_never_upload(self):
        for filename in (".osfcli.config", ".openosf-manifest.jsonl",
                         ".OPENOSF-MANIFEST.JSONL", ".openosf-0123.part",
                         ".OPENOSF-0123.PART"):
            with self.subTest(filename=filename):
                path = Path("transfer") / filename
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"synthetic private payload")
                for flags in ([], ["--dry-run"]):
                    out, err = self.invoke("upload", *flags, str(path),
                                           "qa/safe-name", expect=1)
                    self.assertIn("private transfer records", err)
                    self.assertEqual(out, "")
                    self.assertNotIn("synthetic", err)
                for flags in ([], ["--dry-run"]):
                    out, err = self.invoke("upload", *flags, "-r", "transfer/",
                                           "qa", expect=1)
                    self.assertIn("transfer records", err)
                    self.assertEqual(out, "")
                path.unlink()
        Path("transfer/research.txt").write_bytes(b"approved nonsecret sample")
        out, _ = self.invoke("upload", "--dry-run", "transfer/research.txt", "qa/safe-name")
        self.assertIn("qa/safe-name", out)
        self.ctor.assert_not_called()

    def test_W14_dry_run_exclusions_and_hidden_files(self):
        Path("data").mkdir()
        Path("data/.osfcli.config").write_text("[osf]\ntoken=dummy\n")
        Path("data/.note").write_bytes(b"ok")
        self.invoke("upload", "--dry-run", "-r", "data/", ".", expect=1)
        out, _ = self.invoke("upload", "--dry-run", "--exclude", ".osfcli.config",
                             "-r", "data/", ".")
        self.assertEqual(out, "osfstorage/.note\t2\n")
        self.ctor.assert_not_called()

    def test_R18_W09_changed_source_or_link_during_transfer(self):
        os.environ["OSF_TOKEN"] = "test"
        source = Path("data.bin")
        source.write_bytes(b"old")

        def swap(_):
            source.write_bytes(b"replacement")
            return self.store

        self.project.storage.side_effect = swap
        self.invoke("-p", "abc12", "--allow-write", "upload", "data.bin", "x", expect=1)
        self.store.create_file.assert_not_called()
        if os.name != "posix":
            return
        dest = Path("out")
        Path("elsewhere").mkdir()

        def race(fp):
            dest.rename("original")
            dest.symlink_to("elsewhere", target_is_directory=True)
            fp.write(self.payload)

        self.file.write_to.side_effect = race
        self.invoke("-p", "abc12", "fetch", "d/a.bin", "out/a.bin", expect=1)
        for location in ("original", "elsewhere"):
            self.assertEqual(list(Path(location).iterdir()), [])

    def test_R17_unicode_and_case_collisions(self):
        first = SimpleNamespace(**vars(self.file))
        first.path = "/Café"
        second = SimpleNamespace(**vars(self.file))
        second.path = "/CAFE\u0301"
        self.store.files = [first, second]
        self.invoke("-p", "abc12", "clone", expect=1)
        self.assertEqual(first.write_to.call_count, 1)

    def test_R07_F07_destinations_created_during_fetch(self):
        def race(fp):
            Path("dest").write_bytes(b"written by another process")
            fp.write(self.payload)

        self.file.write_to.side_effect = race
        self.invoke("-p", "abc12", "fetch", "d/a.bin", "dest", expect=1)
        self.assertEqual(Path("dest").read_bytes(), b"written by another process")
        self.assertEqual(list(Path(".").iterdir()), [Path("dest")])

    def test_A01_A02_documented_flags_aliases_and_offline_help(self):
        self.assertEqual(self.invoke("--version"), (f"osf {__version__}\n", ""))
        flags = {
            (): ["-h", "--help", "-u", "--username", "-p", "--project", "-v", "--version",
                 "--allow-write", "--trust-env", "--quiet", "--provider", "--profile", "--json"],
            ("ls",): ["-l", "--long"],
            ("clone",): ["--components", "--manifest", "--verify-manifest", "--supplement",
                         "-U", "--update", "--include", "--folder"],
            ("fetch",): ["-U", "--update", "-f", "--force", "remote", "local"],
            ("geturl",): ["remote"],
            ("upload",): ["-r", "--recursive", "-f", "--force", "-U", "--update",
                          "--dry-run", "--exclude", "--include-supplement"],
            ("rm",): ["target"],
        }
        for verb, options in flags.items():
            with self.subTest(verb=verb):
                help_text, error = self.invoke(*verb, "--help")
                self.assertFalse(error)
                for option in options:
                    self.assertIn(option, help_text)
        self.invoke("upload", "--for", "file", "dest", expect=2)
        self.invoke("--alias", "x", "-p", "abc12", "ls", expect=2)
        self.ctor.assert_not_called()
        os.environ.update(OSF_TOKEN="synthetic-only", OSF_PROJECT="other")
        for username, project in [("-u", "-p"), ("--username", "--project")]:
            self.invoke(username, "alice", project, "abc12", "list")
            self.client.project.assert_called_with("abc12")
            self.assertEqual(self.ctor.call_args.kwargs["token"], "synthetic-only")

    def test_F01_A09_rate_limit_stderr_human_and_json(self):
        from openosf.exceptions import RateLimitError
        cooldown = RateLimitError("Server cooldown in effect", status=429, operation="GET", retry_after=12.25)
        self.client.project.side_effect = cooldown
        out, err = self.invoke("-p", "abc12", "ls", expect=1)
        self.assertEqual(out, "")
        self.assertIn("Retry in 13 seconds.", err)
        out, err = self.invoke("--json", "-p", "abc12", "ls", expect=1)
        self.assertEqual(out, "")
        record = json.loads(err)
        self.assertEqual((record["schema"], record["action"], record["error"]),
                         (1, "error", "RateLimitError"))
        self.assertEqual((record["status"], record["retry_after"]), (429, 12.25))
        self.assertIn("Retry in 13 seconds.", record["message"])
        self.assertEqual(self.client.project.call_count, 2)
        self.file.write_to.side_effect = cooldown
        self.client.project.side_effect = None
        out, err = self.invoke("--json", "--quiet", "-p", "abc12", "clone", "--manifest", expect=1)
        self.assertEqual((out, json.loads(err)), ("", record))
        self.assertFalse(Path("abc12/.openosf-manifest.jsonl").exists())

    def test_R16_F07_disk_exhaustion_and_permission_denial(self):
        dest = Path("Test Drive") / "prior copy"
        dest.parent.mkdir()
        dest.write_bytes(b"previous")
        args = ["-p", "abc12", "fetch", "--force", "d/a.bin", str(dest)]
        with patch.object(cli.shutil, "disk_usage", return_value=SimpleNamespace(free=1)):
            self.assertIn("Insufficient free space", self.invoke(*args, expect=1)[1])
        self.file.write_to.assert_not_called()
        with patch.object(os, "replace", side_effect=PermissionError("Read-only destination")):
            self.assertIn("Read-only destination", self.invoke(*args, expect=1)[1])
        self.assertEqual(dest.read_bytes(), b"previous")
        self.assertEqual(list(dest.parent.iterdir()), [dest])

    @unittest.skipUnless(os.name == "posix", "POSIX volume paths and directory descriptors")
    @unittest.skipUnless(hasattr(os, "O_PATH") and hasattr(os, "fork"), "Linux only")
    def test_R16_output_below_a_parent_that_cannot_be_listed(self):
        # Shared home directories are often mode 711: enter, but do not list.
        with TemporaryDirectory() as tmp:
            parent = Path(tmp) / "home"
            own = parent / "user"
            own.mkdir(parents=True)
            root = os.geteuid() == 0
            if root:
                os.chmod(tmp, 0o755)
                os.chown(own, 65534, 65534)
            os.chmod(parent, 0o111)
            try:
                pid = os.fork()
                if not pid:
                    status = 1
                    try:
                        if root:
                            os.setgroups([])
                            os.setgid(65534)
                            os.setuid(65534)
                        with cli._atomic(own / "new" / "file") as fp:
                            fp.write(b"saved")
                        status = 0
                    finally:
                        os._exit(status)
                self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 0)
                os.chmod(parent, 0o755)
                self.assertEqual((own / "new" / "file").read_bytes(), b"saved")
            finally:
                os.chmod(parent, 0o755)

    def test_R16_unmounted_external_drive_refused_before_directory_creation(self):
        with patch.object(cli.sys, "platform", "darwin"), \
                patch.object(Path, "is_mount", autospec=True, return_value=False) as mounted, \
                patch.object(os, "open", side_effect=AssertionError("Opened missing mount")):
            with self.assertRaisesRegex(OSError, "volume is unavailable"):
                with cli._parent(Path("/Volumes/OSF Test Drive/backups/data.bin")):
                    self.fail("Unexpected access to unmounted volume")
            mounted.assert_called_once_with(Path("/Volumes/OSF Test Drive"))

    @unittest.skipUnless(os.name == "posix", "Open directory descriptor required")
    def test_R16_wrong_destination_identity_during_transfer(self):
        # A second volume appears at the same logical path during a transfer.
        drive = Path("External Drive")
        drive.mkdir()
        prior = drive / "prior.bin"
        prior.write_bytes(b"keep first")

        def swap_drive(fp):
            drive.rename("unplugged")
            drive.mkdir()
            prior.write_bytes(b"keep second")
            fp.write(self.payload)

        self.file.write_to.side_effect = swap_drive
        _, err = self.invoke("-p", "abc12", "fetch", "-f", "d/a.bin", str(prior), expect=1)
        self.assertIn("Destination directory changed", err)
        self.assertEqual(prior.read_bytes(), b"keep second")
        self.assertEqual(Path("unplugged/prior.bin").read_bytes(), b"keep first")
        for location in ("unplugged", drive):
            self.assertEqual([p.name for p in Path(location).iterdir()], ["prior.bin"])
