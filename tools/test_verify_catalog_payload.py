#!/usr/bin/env python3
"""Synthetic checkout only; never reads the real Lab_Train payloads."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('verify_catalog_payload.py')
REL = 'mixed-topic-27b/data/pack/train.jsonl.gz'


def sha(b):
    return hashlib.sha256(b).hexdigest()


class PayloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='catalog-payload-fixture-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.payload = self.root / REL
        self.payload.parent.mkdir(parents=True)
        self.content = b'{"prompt":"fixture"}\n' * 50000
        self.stored = gzip.compress(self.content, mtime=0)
        self.payload.write_bytes(self.stored)
        self.manifest = self.root / 'mixed-topic-27b/MANIFEST.txt'
        self.catalog_path = self.root / 'mixed-topic-27b/catalog.json'
        self.entry = {'id': 'fixture', 'role': 'selected_sealed_pack', 'artifacts': [
            {'path': REL, 'bytes': len(self.stored), 'sha256': sha(self.stored),
             'uncompressed_bytes': len(self.content), 'uncompressed_sha256': sha(self.content)}]}
        self.art = self.entry['artifacts'][0]
        self.catalog = {'schema': 'lab.train.catalog.v1', 'source_commit': 'fixture',
                        'populations': [self.entry], 'file_manifest': {
                            'path': 'mixed-topic-27b/MANIFEST.txt'}}
        self.bind_manifest()

    def bind_manifest(self):
        raw = (f'# bytes  sha256  path\n{self.art["bytes"]}  {self.art["sha256"]}  '
               'pack/train.jsonl.gz\n').encode()
        self.manifest.write_bytes(raw)
        self.catalog['file_manifest']['git_blob_sha1'] = hashlib.sha1(
            b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        self.save()

    def save(self):
        self.catalog_path.write_text(json.dumps(self.catalog))

    def call(self, *args, population='fixture', error=None):
        p = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), population,
                            '--repo-root', str(self.root), *args],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.stderr, '')
        r = json.loads(p.stdout)
        self.assertEqual(p.returncode, 2 if error else 0, r)
        self.assertEqual(r['ok'], not error)
        if error:
            self.assertEqual(r['reason'], error)
        return r

    def test_valid_two_digests(self):
        r = self.call()
        self.assertEqual(r['stored_sha256'], sha(self.stored))
        self.assertEqual(r['uncompressed_sha256'], sha(self.content))
        self.assertEqual(r['uncompressed_bytes'], len(self.content))
        self.assertEqual(r['catalog_sha256'], sha(self.catalog_path.read_bytes()))
        self.assertIn('not archive', r['scope'])

    def test_compressed_same_length_corruption(self):
        self.payload.write_bytes(bytes([self.stored[0] ^ 1]) + self.stored[1:])
        self.call(error='STORED_SHA256_MISMATCH')

    def test_correct_stored_wrong_decompressed_hash(self):
        self.art['uncompressed_sha256'] = 'a' * 64
        self.save()
        self.call(error='UNCOMPRESSED_SHA256_MISMATCH')

    def test_bound_and_exact_length(self):
        self.call('--max-uncompressed-bytes', '10', error='UNCOMPRESSED_BOUND')
        self.art['uncompressed_bytes'] -= 1
        self.save()
        self.call(error='UNCOMPRESSED_SIZE_EXCEEDED')
        self.art['uncompressed_bytes'] += 2
        self.save()
        self.call(error='UNCOMPRESSED_SIZE_MISMATCH')

    def test_truncated_gzip_with_rebound_stored_digest(self):
        broken = self.stored[:-8]
        self.payload.write_bytes(broken)
        self.art.update(bytes=len(broken), sha256=sha(broken))
        self.bind_manifest()
        self.call(error='READ_OR_GZIP_FAILED')

    def test_manifest_pin_and_artifact_disagreement(self):
        self.manifest.write_bytes(self.manifest.read_bytes() + b'# changed\n')
        self.call(error='MANIFEST_PIN_MISMATCH')
        self.bind_manifest()
        self.art['sha256'] = 'b' * 64
        self.save()
        self.call(error='MANIFEST_ARTIFACT_MISMATCH')

    def test_census_and_candidate_never_selected(self):
        for role in ('census_only', 'replacement_candidate'):
            self.entry['role'] = role
            self.save()
            self.call(error='POPULATION_NOT_HISTORICAL_PAYLOAD')

    def test_missing_or_duplicate_population(self):
        self.call(population='missing', error='POPULATION_UNKNOWN_OR_AMBIGUOUS')
        self.catalog['populations'].append(self.entry)
        self.save()
        self.call(error='POPULATION_UNKNOWN_OR_AMBIGUOUS')

    def test_ambiguous_artifact(self):
        self.entry['artifacts'].append(self.art)
        self.save()
        self.call(error='JSONL_GZIP_UNKNOWN_OR_AMBIGUOUS')

    def test_unsafe_or_undeclared_path(self):
        self.art['path'] = 'mixed-topic-27b/data/../train.jsonl.gz'
        self.save()
        self.call(error='MANIFEST_ARTIFACT_MISMATCH')
        self.art['path'] = 'other/train.jsonl.gz'
        self.save()
        self.call(error='NOT_HISTORICAL_DATA_PATH')

    def test_symlink_and_missing(self):
        self.payload.unlink()
        self.call(error='MISSING')
        other = self.root / 'outside.gz'
        other.write_bytes(self.stored)
        self.payload.symlink_to(other)
        self.call(error='SYMLINK')

    def test_duplicate_metadata_key(self):
        self.catalog_path.write_text('{"schema":1,"schema":2}')
        self.call(error='DUPLICATE_JSON_KEY')


if __name__ == '__main__':
    unittest.main()
