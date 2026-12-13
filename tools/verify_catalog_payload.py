#!/usr/bin/env python3
"""Verify one historical catalog JSONL gzip, not an entire pack or its admission."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import time
import zlib

# Reuse the existing historical manifest grammar and local path checks. run_path
# also works under python -I, where the script directory is not on sys.path.
_common = runpy.run_path(str(Path(__file__).with_name('verify_pack_manifest.py')))
load_manifest = _common['load_manifest']
check_regular = _common['_check_regular']
ManifestError = _common['ManifestError']
CHUNK = 1024 * 1024
CATALOG = 'mixed-topic-27b/catalog.json'
MANIFEST = 'mixed-topic-27b/MANIFEST.txt'
DATA_PREFIX = 'mixed-topic-27b/data/'
ROLES = {'mirrored_assembly', 'selected_sealed_pack', 'delta_only'}


class Refusal(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def exact_object(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'DUPLICATE_JSON_KEY')
        result[k] = v
    return result


def checked_path(root, name):
    require(isinstance(name, str) and name and not name.startswith('/')
            and '\\' not in name and '\x00' not in name
            and all(x not in ('', '.', '..') for x in name.split('/')),
            'UNSAFE_PATH')
    st, reason = check_regular(root, name)
    require(reason is None, reason)
    return root / name, st


def bounded_bytes(root, name):
    path, st = checked_path(root, name)
    require(0 < st.st_size <= 2 * CHUNK, 'METADATA_SIZE')
    with path.open('rb') as stream:
        raw = stream.read(2 * CHUNK + 1)
    require(len(raw) == st.st_size, 'METADATA_CHANGED')
    return raw


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def stat_identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def digest_stream(stream, expected_bytes, prefix):
    count, h = 0, hashlib.sha256()
    while True:
        block = stream.read(min(CHUNK, expected_bytes - count + 1))
        if not block:
            break
        count += len(block)
        require(count <= expected_bytes, prefix + '_SIZE_EXCEEDED')
        h.update(block)
    require(count == expected_bytes, prefix + '_SIZE_MISMATCH')
    return h.hexdigest()


def verify(root, population, max_uncompressed=512 * CHUNK):
    start = time.monotonic()
    require(type(max_uncompressed) is int and max_uncompressed > 0, 'BAD_BOUND')
    raw = bounded_bytes(root, CATALOG)
    catalog = json.loads(raw.decode('utf-8'), object_pairs_hook=exact_object)
    require(catalog['schema'] == 'lab.train.catalog.v1', 'CATALOG_SCHEMA')
    entries = [p for p in catalog['populations'] if p['id'] == population]
    require(len(entries) == 1, 'POPULATION_UNKNOWN_OR_AMBIGUOUS')
    entry = entries[0]
    require(entry['role'] in ROLES, 'POPULATION_NOT_HISTORICAL_PAYLOAD')
    choices = [a for a in entry['artifacts'] if a['path'].endswith('.jsonl.gz')]
    require(len(choices) == 1, 'JSONL_GZIP_UNKNOWN_OR_AMBIGUOUS')
    art = choices[0]
    name = art['path']
    require(name.startswith(DATA_PREFIX), 'NOT_HISTORICAL_DATA_PATH')
    size, unpacked = art['bytes'], art['uncompressed_bytes']
    require(type(size) is int and 0 < size <= 100_000_000, 'STORED_BOUND')
    require(type(unpacked) is int and 0 < unpacked <= max_uncompressed, 'UNCOMPRESSED_BOUND')
    for field in ('sha256', 'uncompressed_sha256'):
        require(isinstance(art[field], str) and re.fullmatch('[0-9a-f]{64}', art[field]),
                'BAD_DIGEST')
    require(catalog['file_manifest']['path'] == MANIFEST, 'MANIFEST_PATH')
    manifest_path, _ = checked_path(root, MANIFEST)
    declared, manifest_sha = load_manifest(manifest_path)
    manifest_raw = bounded_bytes(root, MANIFEST)
    require(sha256(manifest_raw) == manifest_sha, 'MANIFEST_CHANGED')
    git_blob = hashlib.sha1(b'blob ' + str(len(manifest_raw)).encode() + b'\0' + manifest_raw).hexdigest()
    require(git_blob == catalog['file_manifest']['git_blob_sha1'], 'MANIFEST_PIN_MISMATCH')
    matches = [(n, b, h) for n, b, h in declared if DATA_PREFIX + n == name]
    require(matches == [(name[len(DATA_PREFIX):], size, art['sha256'])], 'MANIFEST_ARTIFACT_MISMATCH')
    path, before = checked_path(root, name)
    require(before.st_size == size, 'STORED_SIZE_MISMATCH')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        first = os.fstat(stream.fileno())
        require(stat.S_ISREG(first.st_mode) and stat_identity(first) == stat_identity(before),
                'PAYLOAD_CHANGED')
        stored_sha = digest_stream(stream, size, 'STORED')
        require(stored_sha == art['sha256'], 'STORED_SHA256_MISMATCH')
        # Use the same open descriptor; no extraction, no JSONL contents emitted.
        stream.seek(0)
        with gzip.GzipFile(fileobj=stream, mode='rb') as gz:
            content_sha = digest_stream(gz, unpacked, 'UNCOMPRESSED')
        require(content_sha == art['uncompressed_sha256'], 'UNCOMPRESSED_SHA256_MISMATCH')
        require(stat_identity(os.fstat(stream.fileno())) == stat_identity(first), 'PAYLOAD_CHANGED')
    return {'schema': 'lab.catalog-payload-verification.v1', 'ok': True,
            'population': population, 'path': name, 'catalog_sha256': sha256(raw),
            'catalog_source_commit': catalog['source_commit'], 'manifest_sha256': manifest_sha,
            'stored_bytes': size, 'stored_sha256': stored_sha,
            'uncompressed_bytes': unpacked, 'uncompressed_sha256': content_sha,
            'scope': 'one gzip payload only; not archive, quality, rights or admission',
            'elapsed_seconds': round(time.monotonic() - start, 6)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('population', help='exact catalog population id')
    parser.add_argument('--repo-root', type=Path, default=Path(__file__).absolute().parents[1])
    parser.add_argument('--max-uncompressed-bytes', type=int, default=512 * CHUNK)
    args = parser.parse_args(argv)
    try:
        result = verify(args.repo_root, args.population, args.max_uncompressed_bytes)
    except (Refusal, ManifestError) as exc:
        result = {'schema': 'lab.catalog-payload-verification.v1', 'ok': False, 'reason': str(exc)}
    except (OSError, EOFError, zlib.error):
        result = {'schema': 'lab.catalog-payload-verification.v1', 'ok': False, 'reason': 'READ_OR_GZIP_FAILED'}
    except (ValueError, KeyError, TypeError, AttributeError):
        result = {'schema': 'lab.catalog-payload-verification.v1', 'ok': False, 'reason': 'MALFORMED_METADATA'}
    print(json.dumps(result, sort_keys=True))
    return 0 if result['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
