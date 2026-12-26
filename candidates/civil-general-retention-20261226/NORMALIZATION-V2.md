# Short-answer normalization v2 — frozen #177 retention panel

Follow-up to review board 3759 (v1 #183). **No data, gold, original strict
score, v1 file, prompt view, or training manifest modified.** Only a
separate finite extension, triple scorer, differential probes, and blind
review packet tool. This is public post-review diagnostic calibration,
not independent held-model evaluation. Board #3759 reports independent
old/new probes; this change uses the cases listed there and our own
differential probes, not a claimed rerun of the reviewer's retprobe-177
files.

## Scope and semantic decisions

* Shelf label (both questions): English "the thread basket", "a thread
  basket", "the button box", "a button box"; Ukrainian "коробку" and
  "коробку для ґудзиків". The inanimate noun "кошик" has the same
  nominative/accusative form; it is already accepted. No global article
  removal or arbitrary case stripping.
* Plant light (both questions): English "the light", "in bright light",
  "the shade"; Ukrainian "під світлом", "затінку", within the two stated
  alternative locations. These are intentionally short naming answers.
* The three actual possession questions in drawer-key, route-map and
  borrowed-book already accept appropriate "у/в + genitive" in v1.
  Review 3759 also mentions "у Данила"/"у Романа" in the ticket story.
  That story asks FOR WHOM a museum ticket is intended or WHO IS TO RECEIVE
  IT, not who has already received it. "Для Данила"/"для Романа" and the
  corresponding names/datives are already accepted. Do not add the
  possession claim. This is an unsupported/out-of-contract decision,
  not proof that a human could never understand such a short response as
  intended recipient. Ask independent reviewers to adjudicate separately.
* Numeric/time grammar, Answer:/Відповідь: prefix, prepositions and
  punctuation rules, strict answer aliases and v1 policy unchanged. Units,
  "Answer -", markdown wrappers and extra explanation remain outside the
  declared short-answer grammar. Unsupported does not mean semantically
  false. V2 preserves all v1 acceptances, including earlier decisions
  about inflection, without asserting universal grammatical equivalence.

The exact new aliases are scoped by story, language, question and answer
class. New mappings are rejected for duplicate/collision or out-of-scope
keys. V2 never chooses a parse based on the correct answer. It is an
evaluation-only tool, not a free-text semantic validator, and not a
reason to modify historical metrics or tune model/checkpoint selection
on the public test. Other sets need individual review, no automatic
copying of new aliases.

## Reproducibility

    python -m unittest -v
    python normalization_v2_audit.py > NORMALIZATION-V2-DIAGNOSTICS.json
    python score_triple.py --split test --before predictions.jsonl
    python score_triple.py --split test --before before.jsonl --after after.jsonl

Stdlib Python 3. Exact original ID set and id/answer prediction schema;
duplicate/malformed/missing/unknown IDs rejected. Old frozen sources
verified by blob SHA (NORMALIZATION-V2-SOURCES.tsv uses the parent of
this change; original V1 pins also checked). Reports original strict, v1,
and v2 on identical predictions. Paired group-level deltas, transition
counts, strata and descriptive group bootstrap (15 authored groups per
split; no IID row uncertainty). The original protocol.py remains the
required strict matched-budget evaluation; triple scoring is auxiliary.
No retrospective promotion or change of evaluation threshold.

## Actual local diagnostics

| probe type | dev v2 accepted / total | test strict / v1 / v2 accepted |
|---|---:|---:|
| All old policy positives, plus new local equivalents | 630/630 | 180/622/718 of 718 |
| Previous v1 rejected probes | 0/1954 | 0/0/0 of 1956 |
| New opposite-class and explicit negation probes | 0/0 | 0/0/0 of 166 |
| Out-of-scope and unsupported-format probes | 0/2196 | 0/0/0 of 2182 |

The 96 added positive probes include case/prefix formatting of the finite
local aliases; not 96 new independent records. The previous v1 rejected
probe category includes unsupported formats as well as errors. New
unsupported cases include 24 ticket possession phrases (six test
questions/variants times four), cross-scope probes, units, markdown,
and redundant or uncertain answers. No false accept within these authored
probe sets; not independent precision/recall or arbitrary text coverage.

Synthetic paired answer-format change: on the 180 test rows, replace
20 distinct correct concise answers with newly registered equivalent
forms. Strict and v1 regress 20/180 (group macro -1/9); v2 regresses
0/180, macro delta 0. Not actual model results; demonstrates why the
same predictions must be reported under fixed scorer versions separately.

34/34 local tests (24 previous, 6 v2, 4 review packet); CLI blind export
90 rows for uk test and synthetic identical-gold triage validates 90/90.
No independent human review, no model inference/training/retention
measurement and no CI claim. See REVIEW-PROTOCOL.md to obtain actual
independent bilingual reviews without treating a parser as a judge.
