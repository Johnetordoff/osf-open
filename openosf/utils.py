"""Common path and stream rules. Remote paths use POSIX separators everywhere."""
import hashlib
import io
import os
from pathlib import Path
import re
import stat
from urllib.parse import unquote

KNOWN_PROVIDERS = ["osfstorage", "github", "figshare", "googledrive", "owncloud"]
_DEVICE = re.compile(r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)", re.I)
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_DRIVE = re.compile(r"^[a-zA-Z]:")


def _check(segment):
    if segment in {"..", "."} or _CONTROL.search(segment):
        raise ValueError("Unsafe path segment")
    if "\\" in segment or "/" in segment or _DRIVE.match(segment):
        raise ValueError("Use relative POSIX paths")


def norm_remote_path(path):
    """Strip the optional OSF root marker without interpreting parent traversal."""
    path = os.fspath(path)
    if not isinstance(path, str) or path.startswith("//"):
        raise ValueError("Ambiguous path")
    pieces = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        _check(part)
        # Do not silently convert a literal encoded filename into a different path.
        if "%" in part:
            value = part
            for _ in range(4):
                decoded = unquote(value)
                if decoded == value:
                    break
                _check(decoded)
                value = decoded
            else:
                raise ValueError("Excessive path encoding")
        pieces.append(part)
    return "/".join(pieces)


def safe_remote(path, *, allow_root_marker=False):
    """Require a name. Only OSF remote paths may use a single leading slash."""
    path = os.fspath(path)
    if not allow_root_marker and path.startswith("/"):
        raise ValueError("Unexpected absolute path")
    result = norm_remote_path(path)
    if not result:
        raise ValueError("Expected a name")
    return result


def split_storage(path, default="osfstorage"):
    path = norm_remote_path(path)
    first, sep, tail = path.partition("/")
    if sep and first in KNOWN_PROVIDERS:
        return first, tail
    return default, path


def safe_local(root, remote):
    """Join provider data to a chosen root. Reject links, aliases and device names."""
    dest = Path(root)
    parts = safe_remote(remote).split("/")
    for folder in (dest, *dest.parents):
        if folder.is_symlink() or folder.is_junction():
            raise ValueError("Linked destination directory")
    for part in parts:
        if (part.endswith((" ", ".")) or _DEVICE.match(part)
                or any(x in part for x in '<>:"|?*')):
            raise ValueError("Name is not portable. Choose another local path.")
        dest = dest / part
        if dest.is_symlink() or dest.is_junction():
            raise ValueError("Linked output paths are not allowed")
    return dest


def makedirs(path, mode=511, exist_ok=False):
    return os.makedirs(path, mode, exist_ok)


def file_empty(fp):
    if hasattr(fp, "peek"):
        return not fp.peek(1)
    try:
        start = fp.tell()
        fp.seek(start)
    except (AttributeError, OSError) as exc:
        raise ValueError("Use a buffered reader or seekable stream") from exc
    try:
        return not fp.read(1)
    finally:
        fp.seek(start)


def checksum(file_path, hash_type="md5", block_size=65536):
    if hash_type not in ("md5", "sha256") or block_size < 1:
        raise ValueError("Expected md5 or sha256 and a positive block size")
    digest = hashlib.new(hash_type, usedforsecurity=False)
    with open(file_path, "rb") as fp:
        while chunk := fp.read(block_size):
            digest.update(chunk)
    return digest.hexdigest()


def get_local_file_size(fp):
    try:
        info = os.fstat(fp.fileno())
    except (AttributeError, OSError):
        info = None
    if info is not None and stat.S_ISREG(info.st_mode):
        return info.st_size
    try:
        start = fp.tell()
        try:
            return fp.seek(0, io.SEEK_END)
        finally:
            fp.seek(start)
    except (AttributeError, OSError) as exc:
        raise ValueError("Stream size unavailable") from exc
