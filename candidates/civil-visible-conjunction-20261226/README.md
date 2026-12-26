# Visible conjunctive evidence, UK/EN (civil diagnostic, 2026-12-26)

**Public evaluation-only candidate, not training, replay, blind test or an actual
model run.** All situations are original fictional civil/scientific scenes.
No real-person judgments, decisions about personal worth or operational uses.
Evidence states describe the stipulated archive, not real truth or permission
to act. Motivated by Sol board 5229; the natural extraction task is distinct
from the scoped numeric notebooks, single-proposition root attribution and
partial-record revision panels. Do not mix variants, translations or derived
controls with training.

## What is tested

There are two required natural-language propositions in each vignette. Four
local source codes are visible but atom bindings are not given. A source's
latest assertion replaces its initial assertion under **the same source code**;
a withdrawal without replacement is neither affirmation nor negation.
Independent evidence from another source may remain. The relay copies either
the old first-source entry or the second-source entry, but never contributes
its own testimony. Only visible primary records count; no hidden facts,
closed-world inference, or additional logical relationships are stipulated.

Output exactly one JSON object with fields `p1,n1,p2,n2` (all current positive
and negative source codes for propositions 1 and 2, arrays with no repeated
codes) and `status` (S support only, R refutation only, C both, U neither).
Four-valued conjunction: support iff both positive sets are nonempty;
refutation iff either negative set is nonempty. Conflict in one conjunct
does not create support for the conjunction if the other lacks support.
These are exact **all-relevant-evidence** traces, not minimal proofs or
evidence of the model's internal reasoning. The scorer reports exact trace,
final label, joint, self-consistency of the claimed trace's closure, and
stale-positive/relay attribution. It parses the complete continuation,
rejecting extra text, unknown keys/codes and duplicate keys or array entries;
wrong but syntactically valid answers remain failures. Source-code order is
irrelevant. Invalid or missing predictions cannot earn credit.

## Design and independence

12 newly authored paired-language story families, 6 dev and 6 test.
24 settings (3 latest first-source states × 2 second-source states ×
2 independent first-source states × 2 relay origins) × 2 languages =
48 rows per story. 288 dev + 288 test = 576. There is no train split.
Each split has 144 UK and 144 EN rows; each uses 24 own source codes, disjoint
stories and source codes and distinct log-order/wording families (chronological
dev vs mixed-chronology test; active/passive and direct/indirect speech).
Shared instructions and answer grammar are intentional, not held templates.
Every group/language covers all settings. All translations and counterfactuals
stay together. These are 12 independently authored scene families, not 576
independent observations. Label distribution per split: S72, R72, C24, U120;
unbalanced naturally under the full factorial. Report also per-label and
per-group performance when comparing models; do not treat an overall score
as balanced accuracy. The second source is either positive or silent, and
only the first proposition can have direct negative evidence here. Thus this
is a controlled diagnostic of missing premisses/revision, not an exhaustive
conjunction or ethics benchmark.

In the natural view ONLY send the prompt; the opaque ID is for joining
predictions. Keys (*.key.ndjson) are separate. The derived supplied-premise
view uses exactly the current sets as input and asks for closure only; it
deduplicates the relay-counterfactual records (144 unique inputs per split,
288 parents). Never present a supplied view as natural extraction accuracy
or claim a causal mediation effect from the difference. It is not additional
independent data. Compare exact trace and final jointly, plus the derived
closure accuracy. No hidden notebook is used.

## Reproduce and score

```sh
python build.py
python -m unittest -v test_panel
OPENBLAS_NUM_THREADS=1 python audit.py > DIAGNOSTICS.json
# predictions JSONL: exact id, raw (full continuation)
python score.py dev /private/natural-pred.jsonl
python closure_view.py dev export /private/supplied.jsonl
python closure_view.py dev score /private/supplied-pred.jsonl
```

Audit uses Python 3, stdlib, scikit-learn for surface diagnostics. Run from
this directory, with the pinned prior files present at repository-relative
paths; OVERLAP-SOURCES.tsv records their Git blob SHAs from main
2ce195294ef6fddf4f07c0069269c3bed61bbf63 (recursive tree, not truncated).
Scan 163 preexisting civil JSONL/gzip files, 187,848 prompts: no normalized
exact match, no word-5-gram Jaccard >= .25; maximum .004065. 576 new unique
normalized prompts. This is lexical, not proof of semantic non-overlap.
Review of related README/task definitions was performed before authorship.
No independent human bilingual review; author checked all paired proposition
wordings and finite semantic axes. Natural text is authored and rendered, not
independently parsed by the gold oracle; a bilingual semantic review remains
necessary before a formal benchmark release.

## Actual local checks

7 unittest tests passed: all 576 labels vs independent truth table, root
sets, bilingual invariance, relay-origin invariance, withdrawn source
counterfactuals, split disjointness, unique IDs/prompts, exact reproducibility,
strict score, malformed/duplicate/missing prediction controls, supplied-view
deduplication. Artificial answer controls (both splits pooled):

| Control | Right label | Exact trace / joint | Self-consistent closure |
|---|---:|---:|---:|
| Gold | 576 | 576 / 576 | 576 |
| Right label + relay as first support | 576 | 0 / 0 | 480 |
| Right label + stale first support | 576 | 192 / 192 | 480 |
| Right label + omit second support | 576 | 288 / 288 | 384 |
| Wrong label + gold trace | 0 | 576 / 0 | 0 |

Surface diagnostic trained only on the public dev and read once on the public
test: majority 120/288; unigram logistic 95/288; char 3–5-gram logistic
74/288. No feature/model tuning after read. These small template families and
surface probes are not proof of absence of shortcuts; status instructions
are shared and the text intentionally exposes relevant semantic cues.
No actual LLM/CI/GPU run is asserted. This is not a private challenge set.
