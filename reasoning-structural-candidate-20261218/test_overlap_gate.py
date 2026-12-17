"""Offline overlap-receipt regression; no historical bank download / training."""
from pathlib import Path
import tempfile
import gzip
import hashlib
import unittest
from audit_exports import audit_original

FIXTURE = b'{"prompt":"Independent proof controls"}\n'

class OverlapGate(unittest.TestCase):
    def test_plain_and_gzip_use_same_uncompressed_identity(self):
        h = hashlib.sha256(FIXTURE).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            for name, payload in [("v2.jsonl", FIXTURE), ("v2.jsonl.gz", gzip.compress(FIXTURE))]:
                p = Path(d) / name
                p.write_bytes(payload)
                self.assertEqual(audit_original(p, set(), h, 1), {"rows":1, "uncompressed_sha256":h})
                with self.assertRaisesRegex(ValueError,"exact-normalized conflicts"):
                    audit_original(p, {"independent proof controls"}, h, 1)

    def test_empty_wrong_hash_and_wrong_count_are_rejected(self):
        h = hashlib.sha256(FIXTURE).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "wrong.jsonl"
            for payload, n in [(b"",1),(b'{"prompt":"Other proof controls"}\n',1),(FIXTURE,2)]:
                p.write_bytes(payload)
                with self.assertRaisesRegex(ValueError,"Wrong original bank"):
                    audit_original(p, set(), h, n)

if __name__ == "__main__":
    unittest.main()
