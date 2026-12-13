"""Read-only pack manifest verifier regression tests (Python stdlib only)."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import verify_pack_manifest as tool


HEADER = "# mixed-topic-27b pack-1210 file manifest\n# bytes  sha256  path\n"


class ManifestVerifierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "data"
        self.root.mkdir()
        self.manifest = self.base / "MANIFEST.txt"

    def put(self, path, contents):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents)
        return (len(contents), hashlib.sha256(contents).hexdigest(), path)

    def write_manifest(self, entries, header=HEADER):
        self.manifest.write_text(header + "".join(
            f"{size}  {digest}  {path}\n" for size, digest, path in entries
        ), encoding="utf-8")

    def test_valid_sha256_and_metadata_modes(self):
        rows = [self.put("pack-1210/one.jsonl.gz", b"\x1f\x8b" + b"A" * 1024),
                self.put("pack-1210/sub/two.jsonl", b"abc\n" * 30),
                self.put("pack-1210/empty.tsv", b"")]
        self.write_manifest(rows)
        full = tool.verify(self.manifest, self.root)
        self.assertTrue(full["ok"])
        self.assertTrue(full["content_sha256_verified"])
        self.assertEqual(full["declared_files"], 3)
        self.assertEqual(full["verified_files"], 3)
        self.assertEqual(full["verified_bytes"], 1146)
        meta = tool.verify(self.manifest, self.root, mode="size")
        self.assertTrue(meta["ok"])
        self.assertFalse(meta["content_sha256_verified"])
        self.assertEqual(meta["verified_files"], 3)

    def test_same_length_corruption_only_full_mode_fails(self):
        rows = [self.put("a.bin", b"12345678")]
        self.write_manifest(rows)
        (self.root / "a.bin").write_bytes(b"12345679")
        self.assertTrue(tool.verify(self.manifest, self.root, mode="size")["ok"])
        full = tool.verify(self.manifest, self.root)
        self.assertFalse(full["ok"])
        self.assertFalse(full["content_sha256_verified"])
        self.assertEqual(full["errors"], [{"path": "a.bin", "reason": "SHA256_MISMATCH"}])

    def test_wrong_manifest_digest_is_detected(self):
        rows = [self.put("a.bin", b"values")]
        self.write_manifest([(rows[0][0], "a" * 64, rows[0][2])])
        self.assertEqual(tool.verify(self.manifest, self.root)["errors"],
                         [{"path": "a.bin", "reason": "SHA256_MISMATCH"}])

    def test_extra_and_missing_files_are_refused(self):
        rows = [self.put("nested/a.bin", b"hey")]
        self.write_manifest(rows)
        self.put("extra.bin", b"extra")
        x = tool.verify(self.manifest, self.root)
        self.assertEqual(x["errors"], [{"path": "extra.bin", "reason": "UNDECLARED_FILE"}])
        (self.root / "extra.bin").unlink()
        (self.root / "nested/a.bin").unlink()
        self.assertEqual(tool.verify(self.manifest, self.root)["errors"],
                         [{"path": "nested/a.bin", "reason": "MISSING"}])

    def test_symlinks_not_followed(self):
        outside = self.base / "outside.bin"
        outside.write_bytes(b"outside")
        rows = [(7, hashlib.sha256(b"outside").hexdigest(), "unsafe.bin")]
        self.write_manifest(rows)
        try:
            (self.root / "unsafe.bin").symlink_to(outside)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = tool.verify(self.manifest, self.root)
        self.assertEqual(result["errors"], [{"path": "unsafe.bin", "reason": "SYMLINK"}])

    def test_symlink_directory_and_unlisted_symlink_are_refused(self):
        rows = [self.put("ok.bin", b"ok")]
        self.write_manifest(rows)
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "shadow.bin").write_bytes(b"shadow")
        try:
            (self.root / "other").symlink_to(elsewhere, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = tool.verify(self.manifest, self.root)
        self.assertEqual(result["errors"], [{"path": "other", "reason": "UNDECLARED_FILE"}])

    def test_duplicate_unsafe_and_bad_manifest_rows(self):
        valid = self.put("file", b"x")
        cases = [
            [valid, valid],
            [(valid[0], valid[1], "../bad")],
            [(valid[0], valid[1], "/absolute")],
            [(valid[0], valid[1], "./file")],
            [(valid[0], valid[1], "sub//file")],
            [(valid[0], valid[1], "bad\\path")],
            [(valid[0], valid[1], "file ")],
        ]
        for entries in cases:
            with self.subTest(entries=entries):
                self.write_manifest(entries)
                with self.assertRaises(tool.ManifestError):
                    tool.load_manifest(self.manifest)
        self.write_manifest([valid], header="# wrong header\n")
        with self.assertRaises(tool.ManifestError):
            tool.load_manifest(self.manifest)

    def test_non_utf8_and_manifest_symlink_are_refused(self):
        self.manifest.write_bytes(b"# bytes  sha256  path\n\xff\n")
        with self.assertRaises(tool.ManifestError):
            tool.load_manifest(self.manifest)
        self.manifest.unlink()
        target = self.base / "other-manifest"
        target.write_text(HEADER)
        try:
            self.manifest.symlink_to(target)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        with self.assertRaises(tool.ManifestError):
            tool.load_manifest(self.manifest)

    def test_cli_returns_typed_json_and_nonzero_on_corruption(self):
        rows = [self.put("a.bin", b"correct")]
        self.write_manifest(rows)
        cmd = [sys.executable, "-I", str(Path(tool.__file__).resolve()),
               "--manifest", str(self.manifest), "--data-root", str(self.root)]
        good = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertTrue(json.loads(good.stdout)["content_sha256_verified"])
        (self.root / "a.bin").write_bytes(b"bad bad!")
        bad = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(bad.returncode, 2, bad.stderr)
        obj = json.loads(bad.stdout)
        self.assertFalse(obj["ok"])
        self.assertEqual(obj["errors"][0]["reason"], "SIZE_MISMATCH")
        (self.root / "a.bin").write_bytes(b"bad bad")  # same 7 bytes
        mutated = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(mutated.returncode, 2, mutated.stderr)
        self.assertEqual(json.loads(mutated.stdout)["errors"][0]["reason"],
                         "SHA256_MISMATCH")


if __name__ == "__main__":
    unittest.main()
