"""Read-only helpers for explicit file manifests and ZIP metadata inspection."""

from hashlib import file_digest, sha256
from pathlib import Path
import ntpath
import re
import stat
from zipfile import BadZipFile, ZipFile


SHA256 = re.compile(r"[0-9a-fA-F]{64}")


def member_parts(name):
    parts = name.split("/") if isinstance(name, str) else []
    if not parts or any(
        not part or part in {".", ".."} or part.endswith((".", " "))
        or any(char in '<>:"\\|?*' or ord(char) < 32 for char in part)
        or ntpath.isreserved(part)
        for part in parts
    ):
        raise ValueError("Invalid portable member path.")
    return parts


def manifest(root: Path, names):
    """Fingerprint only the supplied root-relative files, in stable path order."""
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Manifest root must be a directory.")
    records = []
    seen = set()
    for name in names:
        path = root
        for part in member_parts(name):
            path /= part
            if path.is_symlink() or path.is_junction():
                raise ValueError("Manifest paths cannot use filesystem links.")
        if name.casefold() in seen:
            raise ValueError("Duplicate manifest path.")
        seen.add(name.casefold())
        if not path.is_file() or not path.resolve(strict=True).is_relative_to(root):
            raise ValueError("Manifest member must resolve to a file inside the root.")
        digest = sha256()
        size = 0
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
        records.append({"path": name, "size": size, "sha256": digest.hexdigest()})
    records.sort(key=lambda record: record["path"])
    return {"member_count": len(records), "members": records}


def verify_manifest(root: Path, expected: dict, names):
    """Compare an expected manifest to the caller's independently selected set."""
    members = expected.get("members")
    if not isinstance(members, list) or type(expected.get("member_count")) is not int:
        raise ValueError("Invalid manifest document.")
    listed = {}
    for item in members:
        if not isinstance(item, dict):
            raise ValueError("Invalid manifest member.")
        name = item.get("path")
        member_parts(name)
        size, digest = item.get("size"), item.get("sha256")
        if (name.casefold() in listed or type(size) is not int or size < 0
                or not isinstance(digest, str) or not SHA256.fullmatch(digest)):
            raise ValueError("Invalid or duplicate manifest record.")
        listed[name.casefold()] = (name, size, digest.lower())
    if expected["member_count"] != len(listed):
        raise ValueError("Manifest count does not match its records.")

    actual = {item["path"]: (item["size"], item["sha256"]) for item in manifest(root, names)["members"]}
    expected_files = {name: (size, digest) for name, size, digest in listed.values()}
    missing = sorted(expected_files.keys() - actual.keys())
    extra = sorted(actual.keys() - expected_files.keys())
    changed = sorted(name for name in expected_files.keys() & actual.keys()
                     if expected_files[name] != actual[name])
    return {"ok": not (missing or extra or changed), "missing": missing, "extra": extra, "changed": changed}


def preflight_zip(path: Path, *, expected_sha256: str | None = None):
    """Check optional digest and ZIP directory names/types without opening members."""
    if expected_sha256 is not None and not SHA256.fullmatch(expected_sha256):
        raise ValueError("Expected a SHA-256 hex digest.")
    issues = []
    seen = set()
    checked = 0
    with path.open("rb") as stream:
        if expected_sha256 is not None:
            if file_digest(stream, "sha256").hexdigest() != expected_sha256.lower():
                return {"ok": False, "members_checked": 0, "issues": [{"code": "digest_mismatch"}]}
            stream.seek(0)
        try:
            with ZipFile(stream) as archive:
                for checked, member in enumerate(archive.infolist(), 1):
                    name = member.orig_filename
                    try:
                        member_parts(name.removesuffix("/"))
                    except ValueError:
                        issues.append({"member": checked, "code": "invalid_name"})
                        continue
                    key = name.removesuffix("/").casefold()
                    if key in seen:
                        issues.append({"member": checked, "code": "duplicate_name"})
                    seen.add(key)
                    mode = stat.S_IFMT(member.external_attr >> 16) if member.create_system == 3 else 0
                    if mode not in {0, stat.S_IFDIR if member.is_dir() else stat.S_IFREG}:
                        issues.append({"member": checked, "code": "unsupported_type"})
        except BadZipFile:
            issues.append({"code": "invalid_archive"})
    return {"ok": not issues, "members_checked": checked, "issues": issues}
