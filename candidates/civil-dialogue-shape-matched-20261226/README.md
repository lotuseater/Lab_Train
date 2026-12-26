# Civil UK/EN dialogue: shape-matched participant binding

Independent candidate only; no training/replay manifest or host change. All
scenarios are fictional peaceful daily life, science learning or civilian
ethics. Eight groups scientific observation, eight groups individual consent,
fair access, expressed choice and individual responsibility. Not actual
people, legal advice, or military material.

## Dialogue and labels

Two independently reporting observers describe four participants or objects
at the same fixed observation/answer moment. A third speaker merely repeats
one of their reports without new evidence. Query one fixed participant or
object. Each original report has per-scope positive, checked negative or
missing observations; no inference from a missing observation. Four labels:
supported (positive only), refuted (negative only), unknown (neither),
conflicting (both). Counts are primary observation roots, irrespective of
their presentation order or repetition. No claim about underlying truth,
intent, legal responsibility or source reliability beyond stated evidence.
Ethical responses additionally preserve individual choice, equal dignity and
scope of attribution. They are scoped evidence judgements, not a complete
normative ethics benchmark.

## Prespecified shape-matched challenge

See PROTOCOL.md. 16 new authored bilingual groups (8/4/4), disjoint by
train/dev/test. Eight cyclic/reversed permutations of the four names per
group, 128 distinct binding worlds. Fixed query target, each world in two
languages and both source presentation orders: 512 records (256/128/128).
Labels exactly 128 each, domains 256 each. Every group-language-order
stratum contains eight variants, two each label and the same word bag,
character bag, total bytes and **every** shape feature used in #173
(global and positional). Same-width nominative/genitive/dative forms or
same-width object identifiers ensure exact feature match. Name pools are
disjoint by split; repeat names within a split refer to fictional local
participants, not the same source/person across stories. Speaker roles and
narrative frames are local to stories. The 512 records are correlated
variants, not 512 independent stories. Each split contains both domains.

Only prompt is model input. Binding, case/group/split, language, order,
domain, label, counts, roots and response are metadata/targets, never
model inputs. Public test is diagnostic, not a private held benchmark.
Do not train on it. Counterfactual scoring measures exact label+counts,
both-correct opposite-label pairs, order and bilingual invariance, every
matched stratum correct, and per-group results. Missing predictions fail.
A feature-only deterministic classifier cannot solve different-label pairs
with identical features. This guarantee is restricted to the audited
feature definitions, not arbitrary neural representations.

## Reproduction

    python build.py
    python -m unittest test_build -v
    python diagnostics.py --local-map /path/to/local.tsv
    python -m unittest -v
    python score.py predictions.jsonl --split test

Core build/tests standard library; diagnostics and full test suite require
scikit-learn 1.8.0 and the prior #173 audit.py at its existing adjacent
repository path. Local map contains two tab-separated columns
repository_path and local. Source manifest pins 24 paths to main
7610da7e7e04bd749627694fcff1808614c5db7a. Check Git blob hashes before
comparing earlier records. Predictions JSONL with id, label, support_count,
against_count. Only scorer sees gold metadata.

## Actual local verification

- 12/12 unit tests (10 core + two diagnostics), 512/512 independent
  template-inverse label/count/ownership checks; no duplicate prompts.
  Inverse checker binds actual names from rendered lines and recomputes
  status without build.gold, but uses authored templates and signs.
  It is not independent natural-language comprehension.
- All 64 strata, 512/512 records exact match on every #173 global and
  positional shape feature; identical character and word bags per stratum.
- 14,360 prior selected records, 24 pinned files verified: zero exact
  normalized duplicates. Max word 5-gram set Jaccard .03681 versus prior,
  .06146 across new splits; no pair >= .25. Bounded lexical comparison,
  not exhaustive semantic deduplication.
- Train-only word 1/2/3-gram NB and all four #173 shape classifiers:
  each language, dev and test 16/64 (25%); opposite-label pairs both
  correct 0/192 per language/split/model. Per-group shape counts in
  DIAGNOSTICS.json, no test tuning. The match rules were fixed before
  diagnostics; local protocol, not external preregistration.
- Author self-review of bilingual dialogue semantics and scope only; no
  independent model/native speaker adjudication on this bank. Narratives
  still share two primary observers, four scopes, one relay, fixed target,
  limited topic types and explicit source status clauses. No external CI,
  LLM training, generalization or retention experiment.

Follow-up to board 3232/3252, candidate #172 and audit #173. Next separate
human-written dialogues with less explicit evidence attribution, more
negation scope and corrections and genuine mixed independent observations,
with private held grammar and roles. A blind model review may help as
a diagnostic, not a substitute for an independent bilingual human.
Before any integration, equal-token and unrelated general language/math/
science/reasoning retention controls, independent review and split audit.
