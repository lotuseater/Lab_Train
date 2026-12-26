# Civil evidence — source attribution corrections (UK/EN)

Independent synthetic candidate, 2026-12-26. Complements provenance/time
(PR #171, corrected scorer in #175): label/count metrics alone cannot detect
wrong source identities. This is an evaluation/training-data candidate, not
an observed model-training or retention result.

## Design

Twelve original paired-language scenario groups, six scientific/everyday
and six civilian ethics (consent, access, individual preference). All
observations concern a fixed proposition and fixed event/object. Two, three
or four distinct first-hand sources report positive, negative or no scoped
observation; all 3^N combinations occur. A dependent relay adds no independent
observation. A later register correction exchanges two author codes, not
the findings; the question asks for the register's evidence status at a
specified cutoff (before or after correction), not hidden ground truth.

Every story and its translations, counterfactuals, local source roles and
story-specific phrases remain in one split. The generic rendering skeleton
and local symbol alphabet A–D are shared (not independently held out).
Dates are local fictional clock times, not actual events. Only the prompt
is input to models; the metadata, labels, responses, root arrays, IDs and
initial signs are excluded. The exact same fixed world has two snapshots
in both languages. Do not randomly split rows or combine with duplicate
revisions as independent examples.

| Split | Groups | Worlds | Rows |
|---|---:|---:|---:|
| train | 6 | 234 | 936 |
| dev | 3 | 117 | 468 |
| test | 3 | 117 | 468 |
| total | 12 | 468 | 1872 |

Each held split has one group for each N=2,3,4. Labels across all splits:
1024 conflicting, 400 supported, 400 refuted, 48 unknown; majority 54.7%.
This is a full factorial control, not a balanced natural distribution.
Unknown means absence of a scoped finding, not observation of absence.
Conflicting is the presence of both supporting and opposing independent
evidence, not a conclusion about the true state. Equity and individual
consent are not determined by vote counts; responses explicitly distinguish
evidence status from ethical conduct. No operational, military or force
examples.

## Reproduction and validation

Python 3 standard library only:

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local-map.tsv > DIAGNOSTICS.json

The local map contains repository_path<TAB>local with one row per path in
OVERLAP-SOURCES.tsv. The actual prior bytes are verified against their
Git blob hashes. Build is deterministic (gzip mtime=0). Eleven tests passed,
including a separate inverse text parser over all 1872 prompts, mutations,
factorial completeness, bilingual and temporal consistency, split isolation,
strict scorer and compressed artifact equality. Author bilingual language
self-review corrected contexts that incorrectly presupposed successful
inspection. No independent human language review or blind annotation yet.

Overlap: 0 normalized exact or word-5-gram Jaccard >= 0.25 cross-split;
maximum 0.195572. Against 14,872 records from 27 pinned earlier data files,
0 exact and 0 at threshold, maximum 0.0137615. This is a scoped lexical
check, not proof of semantic independence across the entire repository.

## Scoring and shortcut control

    python score.py predictions.jsonl --split test

Prediction per line: id, label, support_count, against_count,
support_roots, against_roots. Root order is immaterial; arrays must be
disjoint, unique, in range and match counts. Missing roots fail full
exact; invalid partial roots and duplicates raise errors. Test scorer
reports label/count, exact roots, full exact, both snapshots of changed
identity-only pairs and invariants, bilingual pairs and per-group/N.
For counts-only reporting, omit both arrays, not just one.

All 936 before/after monolingual pairs preserve label and both counts;
624 change root identity, 312 do not. On dev and test each, stale initial
attribution gives label/count 468/468 but full exact 312/468 and exactly
0/156 both snapshots of changed pairs, versus 78/78 invariant pairs.
Gold oracle 468/468; counts-only full exact 0/468.
The oracle controls use known gold annotations and are not trained models.

A train-only multinomial word n-gram baseline predicts the root sign
configuration (uniform class prior, Laplace smoothing, unseen grams ignored;
separate models per language and known N, no other metadata features).
Held test: label accuracy 212/468, 224/468, 210/468 (1,2,3-grams),
full exact 34/468, 35/468, 45/468; all 0/156 changed temporal pairs both
full exact. These weak baselines are not proof against stronger shortcuts.
See DIAGNOSTICS.json for dev, test, and controls.

## Limits and follow-up

There are only 12 authored scenario groups, deterministic swaps, one
fixed dependent relay, reused generic prose, local letter roles, and
public test data. Variants are not independent statistical observations.
No general correction, source-credibility probability, latent truth,
language model result, general-skill retention or human review established.
Keep as a separate diagnostic candidate; independently blind-review
both languages and labels before promotion. For any later training,
measure general-language/math/logic retention on untouched held controls
at matched budget and compare root-aware and label-only evaluation.
