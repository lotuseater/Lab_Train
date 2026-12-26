# Optional type-aware normalization for the frozen #177 general retention bank

Board 3485 reported a review of overly strict exact scoring on the 180 held
rows, including answer prefixes, number words, integer decimals, clock
notation, and ordinary inflection/article variants. The published exact
scorer, dataset, aliases, paired protocol and earlier outputs remain unchanged.
This is a separate, versioned diagnostic evaluation. It never licenses a
different learning/promotion threshold or changes any old test answer.

## Contract

`score_dual.py` reports both the original strict score and the additional
normalized score on the same predictions, including per-group, skill,
language, world, explicit/derived, operation, and paired controls.
With before/after files, both measures report matched group deltas and
group-resampled 95% intervals, not independent row bootstraps.

Policy frozen in this commit (before any new model outputs):

* Common: original strict Unicode/case/space/trailing punctuation normalization
  and at most one anchored "Answer:" or "Відповідь:" prefix.
* Integer answers for seven named groups: short unsigned decimal integers,
  an optional all-zero fraction, and exact cardinal words 0–99 in the proper
  language; Ukrainian decimal comma allowed, English comma not accepted.
  No exponent, arithmetic expression, nonzero fraction, sign or appended unit.
* Clocks for four named groups: valid H:MM or H.MM, optional appropriate
  language-specific preposition; English explicit AM/PM including a.m./p.m.
  Only a stated meridiem is used for 12-hour conversion. No inference from
  the correct answer; invalid hours/minutes rejected.
* Remaining groups: explicit finite answer classes for both base and changed
  worlds from existing aliases plus group/language-specific, manually authored
  additional aliases in normalization-v1.psv. No global stripping of articles,
  prepositions, negation or arbitrary words. For example, "у Левка" and
  "Левку" are listed for the atlas story, not applied to every name.
  A different class never normalizes to the correct answer.

The parser doesn't adjudicate free text or arbitrary semantic equivalence.
It can still reject valid formulations outside this intentionally narrow
policy (e.g. a full explanatory sentence). Additional aliases may require
independent linguistic review; freeze another version before future model
evaluation. The inputs to the normalized scorer are rows and predictions,
not model probabilities; answer aliases are evaluation metadata only.

## Usage

From this directory (standard Python 3):

    python score_dual.py --split test --before predictions.jsonl
    python score_dual.py --split test --before before.jsonl --after after.jsonl
    python normalization_audit.py
    python -m unittest -v

Prediction format is JSONL: {"id":"...", "answer":"..."}. Duplicate JSON keys,
duplicate IDs, unexpected or missing IDs in a complete evaluation are rejected.
The original exact scorer remains available independently; protocol.py's
matched-training-budget check is still the required strict parallel evaluation.

Optional distinct prompt format view for the six held shelf-label question-2
rows identified by the reviewer:

    python score_dual.py --split test --emit-format-inputs > format-v1-test.jsonl

Only a concise container-name instruction is added to these six prompts,
no additional answer content. Output contains only ID and prompt. No other
rows change and all answer metadata remains identical in the view. Use a
separate eval run with recorded prompt-view identity; never compare scores
as though they came from the original prompt distribution. The original
gzip and evaluator files remain unchanged. This optional prompt view and
normalized scoring are separate operations, not mandatory format changes.

## Recorded checks

NORMALIZATION-V1-SOURCES.tsv pins eight source/data/protocol files to
2a56e3f201b17705877b94a8c2a5fb7b41a00e14. Their actual blob SHA is verified
on CLI audit/dual scoring. 24/24 local unittests (17 previous, 7 new).

| Probe set | Dev strict / normalized accepted | Test strict / normalized accepted |
|---|---:|---:|
| Known allowed variants | 180/630 / 630/630 | 180/622 / 622/622 |
| Known different or invalid variants (accepted = error) | 0/1954 / 0/1954 | 0/1956 / 0/1956 |

Probes include both worlds' answer aliases, wrong-class prefixes, negation,
two answers, wrong numbers and clocks, unsupported formats and expected
aliases. They are author-designed parser probes derived from gold and the
frozen policy (not the exact earlier reviewer probe list), not independent
examples or LLM outputs. No general guarantee on semantic precision/recall
from these checks. On a deliberately prefix-only counterexample, strict
score declines from 180/180 to 0/180 while normalized stays 180/180, showing
why both should be retained; this is not an actual forgetting experiment.
Only 15 independent held groups and 15 dev groups. No model training,
actual model evaluation, independent human review or CI claimed.
