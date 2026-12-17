# How to test this candidate without confusing data volume with reasoning quality

This proposal adds a candidate. It does not revise a sealed pack, launch training, or establish a model gain.

## Why add it

- The [specialist training manifest](https://github.com/lotuseater/Lab_Train/blob/c2bdcf38d2c86d1e900941953d40e6e350b430db/reasoning-worked-v2/MANIFEST.json) records 34,696 training rows, of which 2,667 are Ukrainian (7.69%). The dedicated Bayes generator supplied 2,500 training rows (the configured cap), with 98 dev-select and no dev-unseen rows attributed to that writer. This is a named-source count, not a count of every probability problem. The [README](https://github.com/lotuseater/Lab_Train/blob/c2bdcf38d2c86d1e900941953d40e6e350b430db/reasoning-worked-v2/README.md) explicitly notes that some AQuA worked answers remain wrong or untidy.
- The separate [21-topic education pack](https://github.com/lotuseater/Lab_Train/blob/c2bdcf38d2c86d1e900941953d40e6e350b430db/mixed-topic-27b/candidates/all-topics-20261215/README.md) projects 4,705 probability draws / 21,704 answer tokens / 1.47% of row-normalized answer weight, and 4,253 logic draws / 46,739 tokens / 2.69% of that weight. These are planned exposures, not measured training, actual gradient weights, or estimates of the minimum sufficient dose.
- More rows alone do not resolve narrow supervision. Count unique underlying problems, exact answer-changing edits, languages, problem-generating rules, and supervised tokens separately. Views of one problem are not independent samples.

## Recommended 2B then 9B check

Use a versioned **specialist-only** candidate, not a replacement 27B curriculum. Pin the base bank and tokenizer; reject any prompt/group overlap with reachable historical held-out data before admission. Perform independent bilingual review and a hand-audit of complete worked answers stratified by family, language, and counterfactual type. Hold back entire generators or problem families, not merely different translations or parameters, for an additional private confirmation set. The public candidate development splits are for diagnosis, not a blind benchmark.

Run three separately reported arms under the same optimizer settings, paired training seeds, number of updates and supervised-token budget:

1. Current specialist bank (baseline).
2. More surface views of existing training problems, sampling by group (augmentation control).
3. New verified structural problems from this candidate, sampling by group.

Keep the surrounding base-bank dose the same in arms 2 and 3. In the baseline, fill the same token budget with the original bank. If packed forward-token cost differs appreciably, also report forward tokens and wall time, or repeat with matched compute. Record actual delivered exposure and language mix; cap the contribution of any single synthetic generator rather than counting all views as independent evidence.

Before fitting, score simple shortcuts (majority response, cross-language/name cues, one-fact or endpoint-only reasoning where applicable) and verify the counterfactual and invariant pairs. The primary quality results are paired correctness of both versions and correctness of each required intermediate deduction, not endpoint accuracy alone. Report per-family and per-language metrics, paired uncertainty grouped by underlying problem, and retention on unaffected families. If a test is at floor or ceiling for all arms, diagnose and revise the test on development data; do not discard it after inspecting a locked test.

Use 2B for the screening comparison, then confirm the chosen condition and baseline on 9B with unseen problems and new seeds. Only a measured, reproducible improvement justifies using this supplement in the combined model; no new 27B training is implied.
