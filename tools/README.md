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

## Public training-candidate census: exact chat vs derived JSONL

`tools/audit_candidate_prompts.py` has a read-only exact-prompt census for candidate
JSONL. **Without flags**, it retains the original strict recursive scan and
rejects any JSONL lacking an `id/source_id` and `prompt/messages`. That is
intentional, but newer datasets contain **non-chat evidence sidecars** whose
rows intentionally have no prompt or example ID. Do not mutate their schema or
pretend those evidence rows are training examples.

For **one named candidate directory**, use the opt-in complete classification:
`--candidate-dir` accepts only `candidates/NAME` or
`mixed-topic-27b/candidates/NAME`; list every chat JSONL basename using
`--chat-file`, and every evidence-only sidecar using
`--derived-file NAME.jsonl=PINNED_SHA256` (repeat each). The SHA-256 must come
from a **previously reviewed/trusted source record**, not an unchecked live
file you are hoping to qualify. Example, for the four tasks in the existing
temporal-evidence v2 candidate:

~~~bash
# Run at the pinned Lab_Train checkout root after obtaining four independent
# reviewed SHA-256 digests for these exact sidecar bytes.
folder=candidates/temporal-evidence-constraints-v2-20261213
python3 -I -B tools/audit_candidate_prompts.py \
  --candidate-dir "$folder" \
  --chat-file train-first_color.jsonl \
  --chat-file train-parity.jsonl \
  --chat-file train-endpoints.jsonl \
  --chat-file train-majority.jsonl \
  --derived-file "evidence-first_color.jsonl=$PINNED_FIRST_SHA256" \
  --derived-file "evidence-parity.jsonl=$PINNED_PARITY_SHA256" \
  --derived-file "evidence-endpoints.jsonl=$PINNED_ENDPOINTS_SHA256" \
  --derived-file "evidence-majority.jsonl=$PINNED_MAJORITY_SHA256"
~~~

This mode is **fail-closed**: any extra/unlisted `.jsonl`, missing declared file,
nested candidate JSONL, symlink, invalid chat row, malformed derived row,
derived row containing any chat `id/source_id/prompt/messages`, changed digest
or exceeded byte/row bound returns **status=refused/exit 2** without a partial
success report. Successful output reports complete classification of **JSONL
files within only that exact directory**, chat collisions, separate hash-pinned
derived counts, and `candidate_admission:not_granted`. This is **not** a full
checkout audit, a semantic-leakage or license screen, a pack-selection
approval, or evidence that a native model was trained. Files outside that
one named candidate directory are not read.

Offline regressions: `python3 -B -m unittest discover -s tools/tests
-p test_audit_candidate_prompts.py -v`. This auditor does not start a
training job, create a new dataset, inspect any private evaluation, or
bypass the existing Exp owner and native admission gates.
