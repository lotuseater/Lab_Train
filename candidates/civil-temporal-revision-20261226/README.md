# Civil temporal evidence: correcting the past vs reporting a later state

Independent Ukrainian–English candidate, 2026-12-26. Synthetic, civilian only: ordinary scientific observations and civil ethics (e.g. accessibility, consent, fair treatment, individual responsibility). No real persons or incidents, operational decisions, or inference of human worth from membership. Not automatically admitted into training.

## Task

A and B are independent primary authors. Both report on an early time; A originally states positive or negative evidence. B may report positive, negative or no determination at either time. A's later message uses the opposite polarity of A's original report. In one member of each pair, it explicitly corrects that **earlier** report; in the other member, it is a **new observation** at the later time. An unchanged forwarded copy of the original A report appears after the update, but is not an independent root and does not restore superseded evidence. Evaluate both observation times after receipt of all messages, not the state of knowledge before the correction. Do not assume persistence or infer an actual change from different evidence alone.

At each time, `supported` means positive roots only, `refuted` negative roots only, `unknown` neither, and `conflicting` both. These are descriptive evidence states, not logical certainty, calibrated probability, actual consent, or ethical judgments about a person. A correction replaces A at the original time and provides no A observation for the later time. A new observation updates only the later time. B remains independent and unchanged. `opposed` and `same_polarity` compare two nonconflicting, nonunknown evidence states; otherwise comparison is `inconclusive`. The common instructions define the task, not hidden labels.

## Composition and split

| Split | Authored scenario groups | Worlds | Bilingual/wording records |
|---|---:|---:|---:|
| train | 8 | 288 | 1152 |
| dev | 4 | 144 | 576 |
| test | 4 | 144 | 576 |
| Total | 16 | 576 | 2304 |

Eight science and eight civil-ethics groups; 32 hand-authored language-specific templates. Each group crosses 2 original A signs × 3 early B signs × 3 later B signs × 2 update types, then renders 2 languages × 2 question phrasings. Exactly one message line differs in the correction/new-observation contrast. Ukrainian cases, negation and voice vary across scenarios, not as independent factorial variables. Groups, source names and concrete scenario text templates are split-disjoint; the task grammar and instructions are deliberately shared. Never randomly split rows: keep all members of each group together. Test has four groups, not 576 independent examples.

`stories.psv` is UTF-8 source (one line per group/language). Generated gzip is deterministic. `prompt` and localized `response` are the model-facing fields, with `id` used only for matching. Do not expose signs, source grouping, paired IDs, gold labels, domains or other evaluation metadata as model input. Keep held-out rows outside training.

## Evaluation

For each prediction, submit one JSON line with its exact row ID and structured fields, using A and B in the prompt's primary-author order (not display names). Example shape:

```json
{"id":"<row id>","update_type":"correction","early":{"label":"refuted","for_roots":[],"against_roots":["A"]},"late":{"label":"unknown","for_roots":[],"against_roots":[]},"comparison":"inconclusive"}
```

`python score.py predictions.jsonl --split test` reports update type, per-time labels and root sets, both labels/roots, comparison, full exact match, and both-member full/label/root scores for correction/new contrasts, languages and phrasings. Root set order doesn't matter. Missing/invalid predictions are incorrect; duplicate keys, duplicate or unexpected IDs fail. Label and comparison must be consistent with supplied roots. Distinguish pairs with changed and unchanged late labels: both can require changed root provenance. Score structured answers separately from quality of free text.

## Reproducibility and checks

From this directory, Python 3 standard library only:

```sh
python build.py
python -m unittest -v
python diagnostics.py --local-map /path/to/local-map.tsv > DIAGNOSTICS.json
```

The map has header `path<TAB>local_path`, followed by the repository paths in OVERLAP-SOURCES.tsv and local copies of the corresponding pinned files. The diagnostic checks Git blob SHA of each prior file before loading prompts. Selected prior files contain 18,640 rows (35 files), not the entire repository. Both normalized exact and word-five-gram Jaccard ≥ 0.25 checks found zero matches across splits and against these selected rows; maximum cross-split Jaccard 0.16394, or 0.01931 without the shared instruction; prior maximum 0.01149, or 0.01345 without the new instruction. This is a lexical duplicate screen, not proof of semantic uniqueness. Inverse template recognition independently reconstructs signs, time binding, roots and labels from all 2,304 prompts.

Held-out controls (not a learned LLM):

| Control | Both labels correct | Full exact | Both members fully exact |
|---|---:|---:|---:|
| Gold | 576/576 | 576/576 | 288/288 |
| Always correction | see diagnostics | 288/576 | 0/288 |
| Always new observation | see diagnostics | 288/576 | 0/288 |
| Stale early report retained, gold type and late state | see diagnostics | 288/576 | 0/288 |

The stale-report control obtains 576/576 late roots and message types, but only 288/576 early roots. Among 288 held-out mode pairs, 192 change late label; 96 do not, but **all** change late root sets. Fixed-mode and stale controls use gold-derived signs or fields; they are structural negative controls, not predictors.

Train-only, language-specific Laplace multinomial word n-gram classifiers (prompt only, empirical priors) give test joint early+late label scores of 122/576, 129/576, 110/576 for n=1,2,3 respectively; corresponding both-member scores 16/288, 12/288, 0/288. The most common label pair occupies 96/576. In contrast, update-type-only accuracy reaches 576/576 (unigram), 540/576 (bigram), 464/576 (trigram). This is a clear surface cue for the explicitly reported update type, not evidence of temporal composition. Do not use mode-only accuracy as primary success criterion. Full results and strata are in DIAGNOSTICS.json.

Limitations: authored synthetic language, repeated construction, small number of independent held-out groups, A's correction/later polarity always opposite, no early unknown under this design, no partial revisions, no receipt-cutoff task, no independent human linguistic review or actual model/retention experiment. This package does not measure real continual-learning retention. Keep separate general-skill evaluation and pre/post controls before training admission.
