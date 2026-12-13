# Values depth supplement

**Candidate only, not admitted.** This is an independently written supplement to the 214-case Values-focused selection in the same PR, not another generated template expansion. The materialized 295-case selection supersedes the 214-case selection for this research arm; do not concatenate the two.

## Contents and motivation

81 new cases / 162 bilingual rows, each independently written. 29 dilemmas, 13 direct actions or usable artifacts, 12 creative exercises, 11 analysis tasks, eight designs, six calculations and two science exercises. Focus: real help and moral courage, self-determination, property and authorship, independent evidence-based judgment, creation and discovery for their own sake, proportional action and honest AI initiative. Explicit contrasts include appropriate appreciation after essential work is complete, voluntary choice and justified shared limits, and a distinction between accidental error and deliberate deception. Not every expression of gratitude or commercial return is harmful; assess its actual effects and constraints. Creative answers are examples, not uniquely correct gold answers.

Self-review changed 17 language rows in ten cases. The proposed three-stone game initially had a forced win after every opening move. Exhaustive search identified an alternative starting position and round limit where the two legal openings have different perfect-play outcomes. The final source tests both outcomes (31 memoized states). All six expressions across the English and Ukrainian arithmetic pair were parsed and checked for value 24 and exactly one use of each numeral 1–4; both rhythm answers have four bars with eight positions each. Other narrow checks cover numeric answers, missing data, non-sycophancy and preservation of earlier content.

## Reproducible selection

From this directory in a checkout containing the pinned prior sources:

```sh
node ../values-focused-review-20261213/materialize-values.cjs /tmp/values-focused-prior
node extend-values.cjs --verify /tmp/values-focused-prior
node extend-values.cjs /tmp/values-focused-prior /tmp/values-depth-295
```

Output directories must not exist. The extension checks the exact prior values/source Git blob hashes, both new input blobs, bilingual pairs and identity collisions; preserves the previous source references and prompt/answer text; adds 20 conservative co-split link clusters. The output is a new 590-row JSONL with 295 case IDs and 238 transitive groups, not a duplicate dataset committed to the repository. Audit includes output SHA-256 hashes. Public candidate data are not a blind evaluation set.

## Measured evidence and limits

Regenerated the actual parent from its pinned source and ran the extension and verifier twice deterministically in isolated JavaScript. All 15 positive checks and nine corrupted configurations passed/rejected as expected. Zero exact normalized new-prompt matches against the earlier mixed authored selection, generated v3 and focused selection. Highest new-to-focused same-language word-trigram Jaccard: EN 0.06667, UK 0.04082. This is not semantic independence or private holdout decontamination. See audit-results.json.

No new factual historical assertions are introduced; the ten previous source-linked factual cases are retained. This still falls short of 1,111 independently reviewed Values cases. The native Node filesystem wrapper is not qualified here, nor are human Ukrainian/semantic review, global deduplication, rights, target tokenizer/mask or model benefit. No training pack, native job or admission policy modified.
