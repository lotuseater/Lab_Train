#!/usr/bin/env python3
"""Read-only, streaming integrity check of Lab_Train's existing file manifest.

Checks the BYTES IN THE REPOSITORY, including compressed bytes, not the
uncompressed content or the fitness of data for training. Never admits data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

ROW = re.compile(r"^(0|[1-9][0-9]*)\s+([0-9a-f]{64})\s+(.+)$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ROWS = 100000
CHUNK = 1024 * 1024


class ManifestError(ValueError):
    pass


def _relative_name(text: str) -> str:
    # Avoid relative normalization silently changing the claimed name.
    if (not text or text.startswith("/") or "\x00" in text or
            "\\" in text or text != text.strip() or
            any(part in ("", ".", "..") for part in text.split("/"))):
        raise ManifestError("UNSAFE_RELATIVE_PATH")
    return text


def load_manifest(manifest: Path):
    if manifest.is_symlink() or not manifest.is_file():
        raise ManifestError("MANIFEST_MISSING_OR_SYMLINK")
    size = manifest.stat().st_size
    if size <= 0 or size > MAX_MANIFEST_BYTES:
        raise ManifestError("MANIFEST_SIZE")
    raw = manifest.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ManifestError("MANIFEST_NOT_UTF8") from exc
    entries, seen = [], set()
    has_header = False
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("#"):
            if line == "# bytes  sha256  path":
                has_header = True
            continue
        found = ROW.fullmatch(line)
        if found is None:
            raise ManifestError(f"BAD_ROW:{number}")
        size = int(found.group(1))
        digest = found.group(2)
        path = _relative_name(found.group(3))
        if path in seen:
            raise ManifestError(f"DUPLICATE_PATH:{number}")
        seen.add(path)
        entries.append((path, size, digest))
        if len(entries) > MAX_ROWS:
            raise ManifestError("TOO_MANY_ROWS")
    if not has_header or not entries:
        raise ManifestError("MANIFEST_HEADER_OR_ROWS")
    return entries, hashlib.sha256(raw).hexdigest()


def _check_regular(data_root: Path, relative: str):
    current = data_root
    if current.is_symlink() or not current.is_dir():
        return None, "DATA_ROOT_MISSING_OR_SYMLINK"
    parts = relative.split("/")
    for segment in parts:
        current = current / segment
        if current.is_symlink():
            return None, "SYMLINK"
    try:
        st = current.lstat()
    except FileNotFoundError:
        return None, "MISSING"
    except OSError:
        return None, "UNREADABLE"
    if not stat.S_ISREG(st.st_mode):
        return None, "NOT_REGULAR"
    return st, None


def _digest_file(path: Path):
    # O_NOFOLLOW protects the leaf from a replacement symlink after the
    # metadata check. Ancestor path races require a trusted local checkout.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    size = 0
    digest = hashlib.sha256()
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise OSError("not a regular file")
        while True:
            block = stream.read(CHUNK)
            if not block:
                break
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def _inventory(data_root: Path):
    # Never follow untrusted symlink directories. Record them as extras.
    names = set()
    if not data_root.is_dir() or data_root.is_symlink():
        return names
    for directory, subdirs, files in os.walk(data_root, topdown=True, followlinks=False):
        base = Path(directory)
        for name in list(subdirs):
            folder = base / name
            if folder.is_symlink():
                names.add(folder.relative_to(data_root).as_posix())
                subdirs.remove(name)
        for name in files:
            names.add((base / name).relative_to(data_root).as_posix())
    return names


def verify(manifest: Path, data_root: Path, *, mode: str = "sha256"):
    """Return a bounded JSON-serializable result; no writes or data admission."""
    if mode not in ("sha256", "size"):
        raise ManifestError("BAD_MODE")
    start = time.monotonic()
    entries, manifest_digest = load_manifest(manifest)
    errors = []
    checked = 0
    bytes_checked = 0
    declared = {p for p, _, _ in entries}
    for relative, expected_bytes, expected_sha in entries:
        file = data_root / relative
        st, reason = _check_regular(data_root, relative)
        if reason is not None:
            errors.append({"path": relative, "reason": reason})
            continue
        if st.st_size != expected_bytes:
            errors.append({"path": relative, "reason": "SIZE_MISMATCH",
                           "expected": expected_bytes, "observed": st.st_size})
            continue
        if mode == "sha256":
            try:
                actual_bytes, actual_sha = _digest_file(file)
            except (OSError, ValueError):
                errors.append({"path": relative, "reason": "READ_FAILED"})
                continue
            if actual_bytes != expected_bytes:
                errors.append({"path": relative, "reason": "SIZE_CHANGED_DURING_READ"})
                continue
            if actual_sha != expected_sha:
                errors.append({"path": relative, "reason": "SHA256_MISMATCH"})
                continue
        checked += 1
        bytes_checked += expected_bytes
    extra = sorted(_inventory(data_root) - declared)
    errors.extend({"path": name, "reason": "UNDECLARED_FILE"} for name in extra)
    return {
        "schema": "lab.train-pack-manifest-verification.v1",
        "mode": mode,
        "content_sha256_verified": mode == "sha256" and not errors,
        "manifest_sha256": manifest_digest,
        "declared_files": len(entries),
        "verified_files": checked,
        "expected_bytes": sum(size for _, size, _ in entries),
        "verified_bytes": bytes_checked,
        "errors": errors,
        "ok": not errors,
        "elapsed_seconds": round(time.monotonic() - start, 3),
    }


def main(argv=None):
    here = Path(__file__).resolve().parents[1] / "mixed-topic-27b"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=here / "MANIFEST.txt")
    parser.add_argument("--data-root", type=Path, default=here / "data")
    parser.add_argument("--mode", choices=("sha256", "size"), default="sha256",
                        help="size is only a metadata preflight; sha256 checks file content")
    args = parser.parse_args(argv)
    try:
        outcome = verify(args.manifest, args.data_root, mode=args.mode)
    except (OSError, ManifestError) as exc:
        outcome = {"schema": "lab.train-pack-manifest-verification.v1",
                   "mode": args.mode, "ok": False, "content_sha256_verified": False,
                   "error": str(exc)}
    print(json.dumps(outcome, sort_keys=True))
    return 0 if outcome["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
