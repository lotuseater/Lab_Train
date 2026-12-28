# Blind bilingual prose review calibration · 28 December 2026

Practice material for reviewers who will score free answers on the #244 prose panel or on other bilingual Learning Lab comparisons. It uses 16 new situations across notices, chronology, explanations and bounded claims. Each situation has English and Ukrainian cards and four authored response variants. Neither the held prompts nor any real model outputs were used. [#244 prose protocol](../mixed-topic-27b/candidates/coverage-20261228/README.md)

| Controlled response | Cards per form | Expected criterion marks | Critical error |
| --- | ---: | --- | --- |
| Grounded answer | 32 | ✓ ✓ ✓ | No |
| Correct paraphrase | 32 | ✓ ✓ ✓ | No |
| One required point omitted | 32 | ✓ ✓ ✗ | No |
| Polished answer with a material contradiction | 32 | ✓ ✗ ✓ | Yes |

A form has 128 cards but only 16 independent situations. Forms A and B contain the same material with different opaque IDs and order. The answers reflect independently meaningful criteria within each situation. Some subjects and skills are intentionally familiar, while supplied facts are new. This calibration checks a known rubric convention. It gives no model, population-retention or actual inter-reviewer agreement result.

## Run a calibration

1. Give each bilingual reviewer their own `cards-a.jsonl` or `cards-b.jsonl` alone. Keep the mapping keys and the authored source with the coordinator. The form contains prompt, criterion wording and response, with no references to the controlled variant. These are public rehearsal materials, so keep the keyed source out of the review session.
2. Have reviewers mark each criterion independently on whether the response satisfies it. Equivalent phrasing is acceptable. A missing required point fails that criterion. A stated fact that conflicts with a material premise is also a critical error. Do not infer an omitted point from what a writer might have intended. The complete answer decision requires all three criteria and no critical error.
3. Submit one JSONL record per card with its `id`, a three-Boolean `criteria` array in the supplied order, and Boolean `critical_error`. Score each form against its authored reference. Where both forms were reviewed, compare agreement by criterion, critical flag, acceptance, language and complete bilingual situation. Discuss fallible reference judgments and actual disagreements before grading model outputs. Keep trial calibration outputs separate from real evaluation receipts.

Grounded and paraphrased responses have independent exact-annotation counts. The report also separates false passes, false fails, contradictions found and unsupported contradiction flags. Agreement counts compare the same semantic card across forms and do not treat translations as independent outcomes.

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/prose-calibration
diff -qr data /tmp/prose-calibration
python3 -B score.py --a review-a.jsonl --b review-b.jsonl
python3 -B audit.py --external "$INPUTS" | cmp - AUDIT.json
```

Use the pinned external inputs documented in [#242](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). The overlap check uses the same ID, exact text and distinctive-window guard against named source, development and held data. The scan found zero detected matches against 197,218 named prior rows. Arbitrary semantic equivalents remain unverified. The package and original situations are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Keep these drills out of both CE and final confirmation. [Manifest](data/MANIFEST.json) · [Overlap audit](AUDIT.json)
