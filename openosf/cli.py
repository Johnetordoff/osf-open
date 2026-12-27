"""OpenOSF command line and backwards-compatible argparse namespace functions."""
import argparse
import configparser
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import unicodedata
from contextlib import contextmanager, nullcontext
from functools import wraps
from urllib.parse import urlsplit

from . import __version__
from .api import OSF
from .exceptions import IntegrityError, OSFException, RateLimitError, UnauthorizedException
from .utils import KNOWN_PROVIDERS, checksum, norm_remote_path, safe_local, safe_remote, split_storage

_URL_WHITESPACE = re.compile(r"\s")
_CONFIG = Path(".osfcli.config")
_MANIFEST = ".openosf-manifest.jsonl"
_RECORD = ".openosf-record"
_FAILURES = (OSError, ValueError, RuntimeError, EOFError)


def _ini(path=_CONFIG):
    config = configparser.ConfigParser(interpolation=None)
    if path.is_symlink():
        raise ValueError("Refusing a symlinked client configuration.")
    if _regular(path):
        try:
            with path.open(encoding="utf-8") as stream:
                config.read_file(stream)
        except (configparser.Error, UnicodeError):
            raise ValueError("Malformed .osfcli.config. Check the [osf] section.") from None
        if "osf" not in config:
            raise ValueError("Missing [osf] in .osfcli.config.")
    else:
        config.add_section("osf")
    return config


def config_from_file():
    return dict(_ini()["osf"])


def config_from_env(config):
    for key in ("username", "project", "token"):
        value = os.getenv("OSF_" + key.upper())
        if value is not None:
            config[key] = value
    return config


def _get_username(args, config):
    value = getattr(args, "username", None)
    return value if value is not None else config.get("username")


def _setup_osf(args):
    profile = getattr(args, "profile", "production")
    location, alias = getattr(args, "config", None), getattr(args, "alias", None)
    if profile == "production":
        if location is not None or alias is not None:
            path = Path(location) if location else _CONFIG
            if not path.is_file():
                raise ValueError("Missing project configuration.")
            ini = _ini(path)
            config = config_from_env(dict(ini["osf"]))
            if alias is not None:
                # Preserve inherited settings above, but only [projects] can name aliases.
                ini.defaults().clear()
                if not ini.has_option("projects", alias) or getattr(args, "project", None):
                    raise ValueError("Select a single defined project alias.")
                args.project = ini["projects"][alias]
        else:
            config = config_from_env(config_from_file())
        if (config.get("profile", profile) != profile or
                any(k in config for k in ("endpoint", "base_url", "address", "server"))):
            raise ValueError("Conflicting endpoint in configuration. Select a named profile.")
    elif profile in ("test", "uat1"):
        # Never send current-directory or production credentials to another host.
        if location is not None or alias is not None:
            raise ValueError("Use an explicit project ID on test servers.")
        config = {"token": os.getenv(f"OPENOSF_{profile.upper()}_TOKEN")}
    else:
        raise ValueError("Select a known server profile.")
    if getattr(args, "project", None) is None:
        args.project = config.get("project")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", args.project or ""):
        raise ValueError("Please specify a project ID with -p. Test servers require an explicit ID.")
    token = config.get("token")
    if token is not None and (not token or any(c.isspace() for c in token)):
        raise ValueError("The selected token is blank or malformed.")
    username = _get_username(args, config)
    if username and not token:
        raise ValueError("This profile requires a token for sign-in. Password sign-in is disabled.")
    return OSF(username=None, password=None, token=token, profile=profile,
               retry_throttled_reads=True,
               allow_write=getattr(args, "allow_write", False),
               trust_env=getattr(args, "trust_env", False))


def might_need_auth(f):
    @wraps(f)
    def wrapper(args):
        try:
            return f(args)
        except UnauthorizedException:
            raise SystemExit("Not authorized to access this project. Check the selected profile, "
                             "token, scope and project permissions.") from None
    return wrapper


def _json(args, **data):
    if getattr(args, "json", False):
        print(json.dumps({"schema": 1, **data}, ensure_ascii=False))
        return True
    return False


def _progress(args, text):
    if not getattr(args, "quiet", False) and sys.stderr.isatty():
        print(text, file=sys.stderr)


@contextmanager
def _project(args, *, write=False):
    if write and not getattr(args, "allow_write", False):
        raise ValueError("This action changes remote data. Specify --allow-write before the command.")
    osf = _setup_osf(args)
    try:
        if write and not osf.can_login:
            raise ValueError("A token for the selected server is required for writes.")
        yield osf.project(args.project)
    finally:
        osf.session.close()


def _regular(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Expected a regular file. Directories, links and devices are not allowed.")
    return (info.st_dev, info.st_ino, info.st_mtime_ns, info.st_size)


@contextmanager
def _parent(path, *, create=True):
    """Pin each output directory without traversing a substituted symlink."""
    base = path.absolute().parent
    if sys.platform == "darwin" and base.parts[1:2] == ("Volumes",) and len(base.parts) > 2:
        if not Path(*base.parts[:3]).is_mount():
            raise OSError("Destination volume is unavailable.")
    if os.name != "posix":
        for parent in (*reversed(base.parents), base):
            if parent.is_symlink() or parent.is_junction():
                raise ValueError("Output through a link is unsafe.")
            if create:
                parent.mkdir(exist_ok=True)
        yield None
        return
    # Shared systems often allow entering a parent directory but not listing it.
    # O_PATH needs only that search permission. Fall back where it is missing.
    flags = getattr(os, "O_PATH", os.O_RDONLY) | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(base.anchor, flags)
    try:
        for part in base.parts[1:]:
            try:
                nxt = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(part, mode=0o700, dir_fd=fd)
                nxt = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _atomic(path, *, replace=True, size=None):
    """Stage in the same directory. No caller writes directly to the original."""
    path = path.absolute()
    with _parent(path) as directory:
        before = _regular(path)
        if before and not replace:
            raise FileExistsError(f"Local file {path} already exists.")
        if size is not None and size > shutil.disk_usage(path.parent).free:
            raise OSError("Insufficient free space for the staged download.")
        name = ".openosf-" + secrets.token_hex(16) + ".part"
        staged = name if directory is not None else path.parent / name
        dest = path.name if directory is not None else path
        fd = os.open(staged, os.O_CREAT | os.O_EXCL | os.O_RDWR |
                     getattr(os, "O_BINARY", 0), 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "w+b") as fp:
                yield fp
                fp.flush()
                os.fsync(fp.fileno())
            if directory is not None and not os.path.samefile(directory, path.parent):
                raise OSError("Destination directory changed.")
            if before != _regular(path):
                raise FileExistsError("Destination changed during transfer.")
            if replace or os.name == "nt":
                # Windows rename fails on existing destinations.
                move = os.replace if replace else os.rename
                move(staged, dest, src_dir_fd=directory, dst_dir_fd=directory)
            else:
                os.link(staged, dest, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(staged, dir_fd=directory)
            except FileNotFoundError:
                pass


def init(args):
    """Create or edit the current directory's production profile."""
    if getattr(args, "profile", "production") != "production":
        raise ValueError("Use explicit -p and a profile-specific token for test servers.")
    if getattr(args, "config", None) or getattr(args, "alias", None):
        raise ValueError("Init only edits the current directory's .osfcli.config.")
    config = _ini()
    for key in ("username", "project"):
        value = getattr(args, key, None)
        if value is None:
            print(f"{key.capitalize()} (blank keeps current value): ", file=sys.stderr, end="")
            value = input()
        if any(c in value for c in "\r\n\0"):
            raise ValueError("Invalid configuration value.")
        config["osf"][key] = value.strip() or config["osf"].get(key, "")
    out = io.StringIO()
    config.write(out)
    with _atomic(_CONFIG) as fp:
        fp.write(out.getvalue().encode())
    _json(args, action="configured", path=str(_CONFIG))


def _remote(args, raw, *, directory=False):
    explicit = getattr(args, "provider", None)
    if directory and raw in (".", "/"):
        return explicit or "osfstorage", ""
    if directory and not explicit and raw.endswith("/") and raw[:-1] in KNOWN_PROVIDERS:
        return raw[:-1], ""
    if not directory and raw.endswith("/"):
        raise IsADirectoryError("A file path is required.")
    if explicit:
        provider, path = explicit, norm_remote_path(raw)
    else:
        provider, path = split_storage(raw)
    if not path:
        raise ValueError("Expected a name")
    return provider, path


def _safe_url(value):
    if not isinstance(value, str) or not value or _URL_WHITESPACE.search(value):
        return None
    url = urlsplit(value)
    if (url.scheme == "https" and url.hostname and url.username is None
            and not (url.query or url.fragment or "\\" in value)):
        return value
    return None


def _storages(project, args):
    provider = getattr(args, "provider", None)
    return (project.storage(provider),) if provider else project.storages


@might_need_auth
def list_(args):
    """List paths in storage order. Long mode adds GUIDs and unsigned download URLs."""
    as_json = getattr(args, "json", False)
    as_csv = not as_json and getattr(args, "long", False)
    writer = csv.writer(sys.stdout, lineterminator="\n") if as_csv else None
    with _project(args) as project:
        for store in _storages(project, args):
            prefix = None
            for entry in store.files:
                if prefix is None:
                    prefix = _segment(store.name) + "/"
                name = prefix + safe_remote(entry.path, allow_root_marker=True)
                if as_json:
                    _json(args, action="listed", path=name, guid=entry.guid,
                          download=_safe_url(entry.download), size=entry.size)
                elif writer is not None:
                    writer.writerow([name, entry.guid, _safe_url(entry.download)])
                else:
                    print(name)


@might_need_auth
def geturl(args):
    """Print one HTML view URL per path, in input order, for one storage provider."""
    provider, remote = _remote(args, args.remote)
    paths = [remote]
    for raw in getattr(args, "more_remotes", ()):
        other, path = _remote(args, raw)
        if other != provider:
            raise ValueError("Use a separate geturl command for each storage provider.")
        paths.append(path)
    with _project(args) as project:
        store = project.storage(provider)
        urls = [store.resolve(remote).html_url] if len(paths) == 1 else store.view_links(paths)
        # Validate the entire batch before writing any output to a pipeline.
        if not all(_safe_url(url) for url in urls):
            raise ValueError("No unsigned HTTPS view link was supplied.")
        for url in urls:
            if not _json(args, action="view", url=url):
                print(url)


def _download(entry, dest, *, replace, update):
    if _key(dest.name) == str(_CONFIG):
        raise ValueError("Choose another filename. The destination is reserved for local credentials.")
    hashes = entry.hashes or {}
    algo = next((h for h in ("sha256", "md5") if hashes.get(h)), None)
    if algo and not isinstance(hashes[algo], str):
        raise IntegrityError("Invalid remote checksum.")
    expected = hashes[algo].lower() if algo else None
    result = {"verification": algo or "local_only", "id": entry.id}
    if (update and algo and _regular(dest)
            and entry.size in (None, dest.stat().st_size)
            and checksum(dest, algo) == expected):
        result.update(action="skipped", size=dest.stat().st_size,
                      sha256=expected if algo == "sha256" else checksum(dest, "sha256"))
        return result
    with _atomic(dest, replace=replace, size=entry.size) as fp:
        entry.write_to(fp)
        if entry.size is not None and fp.tell() != entry.size:
            raise IntegrityError("Unexpected file length.")
        # The native File validates the strongest available remote digest and
        # computes SHA-256 during streaming. Older file adapters may lack this.
        size = fp.tell()
        digest = getattr(entry, "last_sha256", None)
        if digest is None:
            fp.seek(0)
            digest = hashlib.file_digest(fp, "sha256").hexdigest()
            if algo == "md5":
                fp.seek(0)
                local = hashlib.file_digest(fp, lambda: hashlib.md5(usedforsecurity=False))
                if local.hexdigest() != expected:
                    raise IntegrityError("Digest mismatch.")
        if algo == "sha256" and digest != expected:
            raise IntegrityError("Digest mismatch.")
        result.update(action="downloaded", size=size, sha256=digest)
    return result


@might_need_auth
def fetch(args):
    """Download a single file. Force takes precedence over update."""
    provider, remote = _remote(args, args.remote)
    dest = (Path(args.local) if getattr(args, "local", None)
            else safe_local(Path("."), remote.split("/")[-1]))
    force, update = getattr(args, "force", False), getattr(args, "update", False)
    if _regular(dest) and not (force or update):
        raise FileExistsError(f"Local file {dest} already exists.")
    with _project(args) as project:
        entry = project.storage(provider).resolve(remote)
        result = _download(entry, dest, replace=force or update, update=update and not force)
        if not _json(args, path=str(dest), **result):
            if result["action"] == "skipped":
                print(f"Local file {dest} already matches remote.")
            else:
                _progress(args, f"{dest} · {result['size']} bytes")


def _key(value):
    return unicodedata.normalize("NFC", str(value)).casefold()


def _segment(value):
    if not isinstance(value, str) or "/" in value or safe_remote(value) != value:
        raise ValueError("Invalid provider or resource identifier.")
    return value


def _clean_record(obj):
    """Avoid persisting API links, signed URLs and auth values in metadata."""
    if isinstance(obj, dict):
        return {k: _clean_record(v) for k, v in obj.items()
                if k.lower() not in ("links", "token", "access_token", "authorization",
                                     "view_only", "password", "refresh_token")}
    if isinstance(obj, list):
        return [_clean_record(v) for v in obj]
    if isinstance(obj, str):
        return re.sub(r"(https?://[^\s?#]+)\?[^\s]*", r"\1", obj)
    return obj


def _line(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False) + "\n").encode()


def _supplement(project, root, record):
    """Export authorized metadata and source Markdown separately from hosted files."""
    def save(name, blocks):
        path = safe_local(root, f"{_RECORD}/{name}")
        digest = hashlib.sha256()
        with _atomic(path) as fp:
            for block in blocks:
                fp.write(block)
                digest.update(block)
            size = fp.tell()
        record(action="supplement", path=path, sha256=digest.hexdigest(),
               size=size, verification="local_only")

    def encoded(rows):
        return (_line(_clean_record(row)) for row in rows)

    save("metadata.json", encoded([{"id": project.id, "attributes": project.attributes}]))
    save("logs.jsonl", encoded(project.logs))
    for wiki in project.wikis:
        wid = _segment(wiki.get("id"))
        prefix = f"wikis/{wid}"
        save(f"{prefix}/metadata.json", encoded([wiki]))
        save(f"{prefix}/current.md", [project.wiki_content(wid)])
        versions = list(project.wiki_versions(wid))
        save(f"{prefix}/versions.jsonl", encoded(versions))
        for version in versions:
            vid = _segment(version.get("id"))
            save(f"{prefix}/versions/{vid}.md", [project.wiki_content(wid, vid)])


def _verify(root, args):
    paths = set()
    total = 0
    done = False
    with safe_local(root, _MANIFEST).open("rb") as fp:
        for line in fp:
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("schema") != 1 or done:
                raise ValueError("Invalid manifest.")
            if row.get("action") == "complete":
                if (type(row.get("files")) is not int or row["files"] != len(paths)
                        or type(row.get("bytes")) is not int or row["bytes"] != total
                        or type(row.get("failures")) is not int or row["failures"] != 0):
                    raise IntegrityError("Inconsistent manifest totals.")
                done = True
                continue
            if row.get("action") not in ("downloaded", "skipped", "supplement"):
                raise IntegrityError("The recorded transfer was incomplete.")
            if not isinstance(row.get("path"), str):
                raise ValueError("Invalid manifest path.")
            path = safe_local(root, row["path"])
            key = _key(path.relative_to(root).as_posix())
            if key in paths:
                raise IntegrityError("Duplicate manifest path.")
            info = _regular(path)
            if (not info or type(row.get("size")) is not int or row["size"] != info[-1]
                    or checksum(path, "sha256") != row.get("sha256")):
                raise IntegrityError("Local file failed verification.")
            paths.add(key)
            total += row["size"]
    if not done:
        raise IntegrityError("Missing completion record.")
    if not _json(args, action="verified", files=len(paths)):
        print(f"Verified {len(paths)} local files.")


def _clone_store(args, store, root, record, attempt, folder):
    prefix = _segment(store.name)
    if _key(prefix) in {_RECORD, _MANIFEST}:
        raise ValueError("Storage name collides with client records.")
    names = set()
    entries = store.resolve_folder(folder).walk_files() if folder else store.files
    for entry in entries:
        if not isinstance(entry.path, str):
            raise IntegrityError("Missing file path in directory.")
        rel = safe_remote(entry.path, allow_root_marker=True)
        if folder and not rel.startswith(folder + "/"):
            raise IntegrityError("File lies outside the requested folder.")
        if getattr(args, "include", None) and not any(Path(rel).match(p) for p in args.include):
            continue
        key = _key(rel)
        if key in names:
            raise ValueError("Conflicting names after Unicode or case normalization.")
        names.add(key)
        path = safe_local(root, f"{prefix}/{rel}")
        result = None
        with attempt(path=path, provider=store.provider):
            result = _download(entry, path, replace=True, update=getattr(args, "update", False))
        if result is not None:
            record(path=path, provider=store.provider, **result)


@might_need_auth
def clone(args):
    """Copy selected project files. Components and supplemental data are opt-in."""
    if getattr(args, "verify_manifest", False):
        if not args.output:
            raise ValueError("Specify the local clone root to verify.")
        return _verify(Path(args.output), args)
    with _project(args) as project:
        output = Path(getattr(args, "output", None) or args.project)
        include = getattr(args, "components", False)
        supplement = getattr(args, "supplement", False)
        manifest = getattr(args, "manifest", False)
        folder = getattr(args, "folder", None)
        if folder is not None:
            provider, folder = _remote(args, folder, directory=True)
        if not include and not getattr(args, "quiet", False):
            print("Cloning one node. Use --components for separate child nodes.", file=sys.stderr)
        queue, seen = [project], set()
        failures = files = total = 0
        with (_atomic(safe_local(output, _MANIFEST)) if manifest else nullcontext()) as journal:
            def record(*, action, path=None, **data):
                nonlocal files, total, failures
                data["project"] = guid
                if path is not None:
                    data["path"] = path.relative_to(output).as_posix()
                if action == "failed":
                    failures += 1
                    target = data.get("path") or data["section"]
                    print(f"Incomplete {target} in {guid} ({data['error']}).", file=sys.stderr)
                else:
                    files += 1
                    total += data["size"]
                    if files == 1 or files % 100 == 0:
                        _progress(args, f"{files} files · {total} bytes")
                if journal is not None:
                    journal.write(_line({"schema": 1, "action": action, **data}))
                _json(args, action=action, **data)

            @contextmanager
            def attempt(**where):
                try:
                    yield
                except (UnauthorizedException, RateLimitError, BrokenPipeError):
                    raise
                except _FAILURES as exc:
                    record(action="failed", error=type(exc).__name__, **where)

            while queue:
                node = queue.pop()
                guid = _segment(node.id)
                if guid in seen:
                    continue
                seen.add(guid)
                root = safe_local(output, guid) if include else output
                stores = ()
                with attempt(section="providers"):
                    found = [node.storage(provider)] if folder is not None else list(_storages(node, args))
                    if len({_key(s.name) for s in found}) != len(found):
                        raise ValueError("Ambiguous storage names. Select one using --provider.")
                    stores = found
                for store in stores:
                    with attempt(section="files", provider=store.provider):
                        _clone_store(args, store, root, record, attempt, folder)
                if supplement:
                    with attempt(section="supplement"):
                        _supplement(node, root, record)
                if include:
                    with attempt(section="components"):
                        queue.extend(node.children)
            summary = dict(action="incomplete" if failures else "complete", project=project.id,
                           files=files, bytes=total, failures=failures, components=include,
                           folder=folder, include=getattr(args, "include", None),
                           supplement=supplement, profile=getattr(args, "profile", "production"))
            if journal is not None:
                journal.write(_line({"schema": 1, **summary}))
        # A completed transfer only becomes final once the manifest has been committed.
        _json(args, **summary)
        if failures:
            raise OSFException(f"Incomplete clone. {failures} failure(s). Re-run with -U to retry.")
        _progress(args, f"Finished · {files} files · {total} bytes")


def _private_transfer_artifact(name):
    """Do not export credentials, transfer journals or incomplete payloads."""
    normalized = _key(name)
    return (normalized in {str(_CONFIG), _MANIFEST}
            or normalized.startswith(".openosf-") and normalized.endswith(".part"))


def _upload_plan(args, target):
    source = Path(args.source)
    if source.is_symlink() or source.is_junction():
        raise ValueError("Cannot upload a linked source.")
    include_supplement = getattr(args, "include_supplement", False)
    if not include_supplement and any(_key(p) == _RECORD for p in source.resolve().parts):
        raise ValueError("Project history stays local by default. Review it before using --include-supplement.")
    if not getattr(args, "recursive", False):
        if _private_transfer_artifact(source.name):
            raise ValueError("Cannot upload client configuration or private transfer records.")
        original = _regular(source)
        if not original:
            raise FileNotFoundError("Missing source file.")
        yield source, target, original
        return
    if not source.is_dir():
        raise ValueError("Recursive upload requires a directory.")
    prefix = "" if os.fspath(args.source).endswith(("/", os.sep)) else source.name

    def failed(exc):
        raise exc

    for folder, dirs, files in os.walk(source, onerror=failed):
        # Prune before descending, including records in child project exports.
        if not include_supplement:
            dirs[:] = [name for name in dirs if _key(name) != _RECORD]
        dirs.sort()
        for sub in dirs:
            child = Path(folder) / sub
            if child.is_symlink() or child.is_junction():
                raise ValueError("Linked directory in upload tree.")
        for item in sorted(files):
            path = Path(folder) / item
            rel = path.relative_to(source).as_posix()
            if any(Path(rel).match(pattern) for pattern in getattr(args, "exclude", ())):
                continue
            if _private_transfer_artifact(item):
                raise ValueError("Remove local client configuration or transfer records from the upload tree.")
            original = _regular(path)
            if not original:
                raise FileNotFoundError("Source disappeared.")
            remote = safe_remote("/".join(s for s in (target, prefix, rel) if s))
            yield path, remote, original


@contextmanager
def _open_source(path, original):
    """Reject links and files changed between planning and upload."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with _parent(path, create=False) as directory:
        if _regular(path) != original:
            raise OSError("Local file changed before upload.")
        fd = os.open(path.name if directory is not None else path, flags, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino, info.st_mtime_ns, info.st_size) != original:
                raise OSError("Local file changed while opening.")
            yield stream


@might_need_auth
def upload(args):
    """Create files. A trailing slash on a recursive source copies its contents."""
    provider, target = _remote(args, args.destination, directory=getattr(args, "recursive", False))
    plan = list(_upload_plan(args, target))
    if getattr(args, "dry_run", False):
        for path, name, original in plan:
            size = original[-1]
            if not _json(args, action="planned", path=name, provider=provider, size=size):
                print(f"{provider}/{name}\t{size}")
        return
    with _project(args, write=True) as project:
        store = project.storage(provider)
        with store.bulk():
            for idx, (path, name, original) in enumerate(plan):
                try:
                    with _open_source(path, original) as fp:
                        store.create_file(name, fp, force=getattr(args, "force", False),
                                          update=getattr(args, "update", False))
                except _FAILURES:
                    _json(args, action="failed", path=name, provider=provider)
                    for _, remaining, _ in plan[idx + 1:]:
                        _json(args, action="unattempted", path=remaining, provider=provider)
                    raise
                _json(args, action=store.last_action, path=name, provider=provider, size=original[-1])
                _progress(args, f"{idx + 1}/{len(plan)} · {original[-1]} bytes")


@might_need_auth
def remove(args):
    """Delete one explicitly selected file and verify remote absence."""
    provider, target = _remote(args, args.target)
    with _project(args, write=True) as project:
        project.storage(provider).resolve(target).remove()
        _json(args, action="removed", path=target, provider=provider)


def _parser(prog):
    p = argparse.ArgumentParser(prog=prog, allow_abbrev=False,
                                description="Manage files on OSF projects and export local copies.")
    selector = p.add_mutually_exclusive_group()
    selector.add_argument("-p", "--project", help="OSF project, component or registration ID")
    selector.add_argument("--alias", help="Select an ID in the [projects] section of the chosen config")
    p.add_argument("--config", metavar="FILE", help="Explicit production config instead of .osfcli.config")
    p.add_argument("-u", "--username", help="Legacy username. Official profiles require tokens.")
    p.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--profile", choices=("production", "test", "uat1"), default="production",
                   help="Server profile. Test profiles use OPENOSF_TEST_TOKEN or OPENOSF_UAT1_TOKEN.")
    p.add_argument("--provider", help="Select storage explicitly and treat the full path literally")
    p.add_argument("--allow-write", "--write", action="store_true", help="Enable authorized file changes")
    p.add_argument("--trust-env", action="store_true", help="Use configured environment proxies")
    p.add_argument("--json", action="store_true", help="Emit version 1 newline-delimited JSON")
    p.add_argument("--quiet", action="store_true", help="Suppress progress and informational notes")
    verbs = p.add_subparsers(dest="command")

    def verb(name, f, aliases=()):
        sub = verbs.add_parser(name, aliases=aliases, help=f.__doc__, description=f.__doc__,
                               allow_abbrev=False)
        sub.set_defaults(func=f)
        return sub

    verb("init", init)
    listing = verb("list", list_, ("ls",))
    listing.add_argument("-l", "--long", action="store_true", help="CSV with path, GUID and download URL")
    copy = verb("clone", clone)
    copy.add_argument("output", nargs="?", help="Local output directory, defaults to project ID")
    copy.add_argument("--components", action="store_true", help="Include child projects in GUID folders")
    copy.add_argument("--folder", help="Limit file traversal to one remote folder")
    copy.add_argument("--include", action="append", metavar="GLOB", help="Select matching file paths")
    copy.add_argument("--supplement", action="store_true", help="Include project metadata, logs and wiki history")
    copy.add_argument("--manifest", action="store_true", help=f"Save {_MANIFEST} under the output directory")
    copy.add_argument("--verify-manifest", action="store_true", help="Verify the local copy offline")
    take = verb("fetch", fetch)
    take.add_argument("remote")
    take.add_argument("local", nargs="?")
    view = verb("geturl", geturl)
    view.add_argument("remote", help="File path in the selected project")
    view.add_argument("more_remotes", nargs="*", metavar="extra_path", help="More files in the same storage")
    push = verb("upload", upload)
    push.add_argument("source")
    push.add_argument("destination")
    push.add_argument("-r", "--recursive", action="store_true")
    push.add_argument("--dry-run", action="store_true", help="Preview local upload plan without a request")
    push.add_argument("--include-supplement", action="store_true",
                      help="Include exported project metadata, logs and wiki history in .openosf-record")
    push.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                      help="Skip matching files in recursive uploads")
    for sub in (take, push):
        sub.add_argument("-f", "--force", action="store_true", help="Replace even when content matches")
    for sub in (take, push, copy):
        sub.add_argument("-U", "--update", action="store_true", help="Skip matching files by digest")
    verb("remove", remove, ("rm",)).add_argument("target")
    return p


def main(argv=None, *, prog=None):
    """Return a process status. argparse handles --help, --version and syntax errors."""
    p = _parser(prog)
    args = p.parse_args(argv)
    if not args.command:
        p.print_help()
        return 0
    try:
        args.func(args)
        return 0
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 1
    except (*_FAILURES, SystemExit) as exc:
        message = str(exc) or type(exc).__name__
        if getattr(exc, "retry_after", None) is not None:
            message += f" Retry in {math.ceil(exc.retry_after)} seconds."
        message = re.sub(r"https?://\S+", "[URL]", message)
        message = "".join(c if c.isprintable() else " " for c in message)[:500]
        if args.json:
            print(json.dumps({"schema": 1, "action": "error", "error": type(exc).__name__,
                              "message": message, "status": getattr(exc, "status", None),
                              "retry_after": getattr(exc, "retry_after", None)}), file=sys.stderr)
        else:
            print(f"{p.prog} {args.command}: {message}", file=sys.stderr)
        return 1
