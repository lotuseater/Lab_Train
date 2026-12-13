# Values-focused review, 2026-12-13

**Candidate, not admitted.** This is a dedicated, conservative Values-only selection derived from the exact mixed-topic candidate inputs and the practical-review supplement in the same PR. It does not modify or delete any prior source, selected pack, private evaluation or active training job. Do not concatenate this materialized selection with its source candidates, or count translations as independent cases.

## Requirements recovered

Freedom, goodness, truth, creativity: respect agency, property, privacy and equal dignity; act effectively to help victims and prevent avoidable harm; do not prioritize politeness, profit, social harmony or symbolic approval over the actual good; resist coercion and evidenced wrongdoing without fabricating claims or assigning collective guilt; preserve creativity as an intrinsically valuable human activity as well as a means to constructive discovery. Avoid rote moral slogans, unnatural language and template shortcuts. The shared chat URL could not be opened; requirements recovered from the available conversation history and current user instructions.

## Coverage and corrections

- Legacy scope: 246 standalone rows / 123 cases plus 4,640 generated rows / 464 context-condition cases across 58 authored cards (4,886 rows).
- Retain the 123 standalone cases as candidates. Apply 41 focused corrections (11 of the 123 also come from sources edited or self-edited in the preceding practical review; the measured ledger identifies 9 other cases retained with earlier corrections). Explicitly verify the ten sourced factual cases against the historical/legal sources in review-policy.json.
- Retire the 464 generated cases from this selection, including all five wording forms in both languages. Each of the 58 underlying cards has an individually authored, concrete bilingual replacement. This is retirement for template shortcut and context-fit concerns, **not** an assertion that all 4,640 rows are individually false or useless.
- Add 33 genuinely new standalone cases, including personal courage, creative writing, research, ownership, proportional duty and actual assistance rather than performative agreement.
- Output: 428 bilingual rows / 214 cases / 180 conservative co-split groups, 10 factual cases. No generated rows, exact normalized prompt collisions, or exact new-vs-prior prompt overlap. Source ID and group closure are verified.

The two new training shards contain only 182 new rows (91 cases), not the materialized 428. Original rows and the corrected selection are mutually exclusive training alternatives. If combining with Politics, carry forward cross-topic group closure and avoid resampling the same prior rows through multiple manifests. The 678-entry generated review ledger includes every old case and every replacement/new case; each row count is explicit. The automated disposition is not a certificate of independent human review.

## Reproduce

From this directory in a checkout containing this PR and its pinned sources:

```sh
node materialize-values.cjs --verify
node materialize-values.cjs /tmp/values-focused-20261213
```

The directory must not exist. The output contains values.jsonl, review-ledger.jsonl, sources.json and audit.json with output SHA-256s. The materializer validates the exact input blob identities and uses the existing practical-selection core. No output corpus is committed, preventing accidental double ingestion. The source selection and verifier were run with pinned content in isolated JavaScript; 14 positive checks and 10 rejected corruptions, two deterministic replays. The final CLI filesystem wrapper is not executed here.

## Remaining work

This revision substantially improves context-specific learning material but does **not** meet the earlier goal of at least 1,111 substantively distinct cases. No additional Cartesian multiplication was performed. Expand independently written cases before any controlled augmentation. Require independent semantic and Ukrainian-language review, full-corpus/private-holdout contamination checks, rights/license verification, target tokenizer/mask validation, and matched token-budget small-model experiments before 27B admission. Compare authored-only vs reviewed augmentation with factual calibration, actual helpfulness, independent judgment, reversals, creative quality and general capability retention. No training benefit is claimed.
