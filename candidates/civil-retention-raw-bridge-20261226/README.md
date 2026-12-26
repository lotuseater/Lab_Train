# Bridge for civil quantitative and literal-rule raw completion receipts

Follow-up to Lab_Train #195–198 and BOARD 4117/4126. No new dataset rows,
training/replay manifest, model, old scorer, or previous files changed.
Evaluation's #2767 already sealed **civil-quant-dev-v1** at probabilistic-
learning-lab `437a8e3e888f640488331e4351d910175dc44fb3` and queued model
comparisons. This independent scorer adapter is not a new dispatch.
No actual full dev model result was available at authoring time. Test panels
are not being read by a model or selected upon; synthetic scorer controls are
not model training/inference.

## Verify the real fixture (96 dev rows)

SOURCES.tsv pins the two Lab_Train panels and #195/#196 code; LAB-SOURCES.tsv
pins the authorized Lab sources from #2767. Supply the actual files from that
commit (not copies regenerated from this script) and run:

```
python bridge.py verify-fixture \
  --source PATH/dev.jsonl --fixture PATH/civil_quant_dev_v1.jsonl \
  --key PATH/civil_quant_dev_v1.key.jsonl \
  --manifest PATH/civil_quant_dev_v1.manifest.json
```

The source blob is byte-identical to decompressed #197 dev, verified by Git
blob and SHA256. Every fixture/key field is compared by ID (prompt, full
teacher-forced text, reference, grader, language, operation, group, world,
topic). Manifest hashes and counts are checked. Result: 96/96, 16 groups,
exactly matched. No test data entered the Lab fixture.

## Read a real complete Lab compare receipt

```
python bridge.py lab --result RESULT.json \
  --native-include /path/to/probabilistic-learning-lab/tools/lab-nn/include \
  --evidence-kind runner_reported
```

The native include directory must contain the exact #2767 versions of
labnn/eval_panel.h and labnn/paired_compare.h. The program verifies their
Git blob hashes and builds native_read.cpp with g++ C++23 in a fresh temporary
directory. It calls the real `labnn::eval_panel::read` with the registered
logic/value graders over the very same raw strings. No Python reimplementation
of the native grader. This is the #2767 reader, not proof a later runner used
that revision. The receipt must have exactly the 96 IDs, exact prompts,
newline-prefixed references and both original/trained raw text values.
For wrapped results pass an explicit `--compare-pointer /result/compare`
(adapt to actual structure; JSON object strings along the pointer are decoded).
No heuristic search by reference, shifting missing IDs, filtering to answered
rows, or accepting prompt suffix only. A context-cut or partial receipt is
rejected rather than interpreted as forgetting. The six-row native test
fixture is deliberately rejected as an incomplete receipt.

Report `native_correct` (pinned Lab reader) and frozen `whole_correct` separately,
plus finite typed first-atom validity/correctness and repeated/conflicting/
unparsed residue. Native reader can accept first value or synonyms that the
whole-response rubric rejects; first-atom diagnostic is a third, different
finite grammar, *not* the native grader. Neither one implies full correctness.
A native-vs-whole contingency table counts their agreement and disagreement.

The #2767 receipt schema's samples have no authenticated termination reason.
Both arms are explicitly marked `unknown` for finish reason; do **not** infer EOS
from a trailing newline or answer length. Stop and joint-correct+clean metrics
are omitted when any row lacks stop metadata; known counts and reason transitions
are still reported. This receipt path establishes exact ID/prompt/reference
alignment, not equal weights, tokenizer, decode budget, seed or actual stopping.
The example command's evidence_kind is a caller assertion, not authenticated.
Obtain real runner records separately before a quality/retention verdict.

## Generic paired receipt adapter (both new panels)

```
python bridge.py paired --panel quant --split dev \
  --before before.jsonl --before-meta before.meta.json \
  --after after.jsonl --after-meta after.meta.json
```

Or `--panel rules`. Raw JSONL and metadata fields are the same as #196
(`panel` is now quant/rules). Exact panel/raw hashes, all IDs and same declared
prompt/tokenizer/seed/runner/config/budget/evidence kind; arm labels distinct.
Other metadata assertions are not authenticated by this script. No pooled
dev/test runs or fabricated manifests. Optional `--native-include` uses the
pinned native comparator **only for quant dev**. For the rule panel, no claim
of matching a Lab native grader. Frozen scores are #197/#198's actual canonical
whole rubric. First atom is gold-independent and row-type/language constrained.
A whole rule label may not be replaced by a foreign-language synonym; a whole
signed integer excludes units or additional numbers. The program refuses
oversized raw output using #195's audit contract.

Reuses #195 classify/text_atom and #196 transition, grouped pairing and bound
logic without editing them. In addition to row/group transitions, compute
base/changed and base/irrelevant both-correct transitions (per language, grouped
by story); rules also base/missing and asymmetric versus symmetric permutation
twins separately. Never treat two language versions or multiple worlds as
independent trials. Exact conditional IID any-regression upper bound is design
sensitivity only; the public authored groups are not a probability sample,
and no promotion/no-forgetting conclusion follows.

## Reproducible checks

```
python -m unittest -v test_bridge
python bridge_controls.py quant
python bridge_controls.py rules
python bridge_controls.py native --lab-dir PATH
python diagnostics.py --lab-dir PATH > DIAGNOSTICS.json
```

PATH (for the last two commands) contains the exact authorised #2767 files:
`labnn/eval_panel.h`, `labnn/paired_compare.h`, `dev.jsonl`,
`fixture.jsonl`, `key.jsonl`, `fixture.manifest.json`,
`partial-fixture.json`; hashes and original repository paths in
LAB-SOURCES.tsv. These are not duplicated here. Compile local g++14.2 C++23.
8 unit tests; 5 synthetic contrasts on 960 frozen rows (9,600 temporary output
records), cross-check whole scores against the original panels. Correct vs
repeat, correct vs conflicting later atom, wrong, unknown residue, content-
identical length stop. Separate extra native control on 96 dev rows (192
temporary outputs): original gold and trained gold followed by a contradictory
second answer on another line. The real pinned native reader scores 96/96 on
both, first atom 96/96 on both, strict whole 96/96 -> 0/96. Unknown stop metadata
in both arms; termination metrics omitted. This deliberately adversarial
format control is not an estimate of actual model behavior. All 40 asymmetric
test permutation pairs lose strict both-correct while first-atom pair scores
remain 40/40 on the synthetic correct-first/conflicting-suffix contrast.
The full diagnostic includes counts rather than any synthetic datasets.

Next: use the existing queued dev comparisons once full raw receipts arrive.
Request exact prompt coverage and genuine finish/budget metadata from the
runner; report official and frozen metrics separately, answer-only NLL separately.
Do not tune on test or run the held panel repeatedly. Independent bilingual
review of the underlying panels remains necessary.
