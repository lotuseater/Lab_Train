# Read-only integrity verification for a Lab_Train checkout

This directory contains a small standard-library-only verifier for the existing
`mixed-topic-27b/MANIFEST.txt`. It does not create, amend, accept, train on, or
redact a dataset.

From the repository root, run:

```bash
# Quick inventory preflight. Counts + byte sizes only; does NOT verify hashes.
python3 -I -B tools/verify_pack_manifest.py --mode size

# Definitive check of the compressed/archived bytes recorded in MANIFEST.txt.
python3 -I -B tools/verify_pack_manifest.py --mode sha256

# Test the verifier without touching production data.
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v tools.test_verify_pack_manifest
```

The command emits one machine-readable JSON object and exits **0 only on
success**, **2 on any mismatch/refusal**. A complete, hash-verified pass
requires `ok:true`, `content_sha256_verified:true`,
`verified_files == declared_files`, an empty `errors` array, and a
pin to the exact Lab_Train commit and manifest SHA-256. `--mode size`
can return `ok:true` while `content_sha256_verified:false`; never
describe that as a content-integrity pass. Do not interpret a source
merge or a successful data checksum as native experiment admission.

The supplied manifest is a list of **stored-file bytes**, not a table
of decompressed JSONL checksums. The verifier streams one MiB at a
time and hashes the compressed `.jsonl.gz` bytes and the `.tar.zst`
as stored. It does not decompress, parse answers, validate tokenizer
masks, inspect data rights or licenses, or check similarity with a
private held-out benchmark. The source pack's scientific/data-quality
and publication/selection gates remain independent.

For a custom staged checkout (for example, a read-only extracted
archive), supply both paths explicitly:

```bash
python3 -I -B tools/verify_pack_manifest.py \
  --manifest /staging/mixed-topic-27b/MANIFEST.txt \
  --data-root /staging/mixed-topic-27b/data \
  --mode sha256
```

The implementation refuses missing, extra, duplicate, non-regular and
symlinked paths, malformed rows and unsafe traversal. It does not
follow symlink directories; a physical attacker changing ancestor
directories concurrently is outside this lightweight offline trust
boundary. Run from a trusted read-only checkout.

### Evidence at initial implementation (13 December 2026)

On the exact public `Lab_Train` commit
`05e1b74e6640044ec55ee1b07333be5cc8b1cfb8`, the GitHub
MANIFEST listed **67 files totaling 199,077,580 bytes**. Independent
comparison with the GitHub tree found **67/67 exact relative-path
matches, 67/67 size matches and zero unlisted data files**. This was
a **GitHub metadata comparison, not a full SHA-256 content pass**.
The full 199 MB verification on the actual checkout remains the
normal next operational witness.

Isolated fixture coverage: valid and empty files, size-only versus
full-hash behavior, same-length content corruption, wrong declared
digest, changed size, missing/extra files, manifest/header and
duplicate rejection, path traversal, directory/leaf symlinks, invalid
UTF-8 and end-to-end CLI exit codes. This verifier deliberately
does not implement a second training-data-selection or ingestion
framework. Dataset curator and experiment owner must approve a
separate *scientific* training decision using original pack identity,
answer validity, decontamination, license and model-evaluation evidence.
