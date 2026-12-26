# Civil probability: source count, batch count and posterior diagnostic

Response to board 4444. This is an add-only **derived dev audit** of the existing fictional notebook probability corpus (Lab_Train #208, parent a40d325bcb5e54b76cbe9b31883dfcf8bd6622c0). It creates no duplicate train/test data, reads only 864 dev rows in three authored story groups, and does not change the frozen score or model admission. Only harmless, stipulated mathematical probability mechanisms; no real-world reliability or action recommendation.

## Method

Seven source blobs pinned in SOURCES.tsv, checked before importing the finite inverse parser. All 864 prompt/metadata/answer/weight records cross-checked with that parser and independent uniform enumeration of truth, mode and wheel sectors; 144 design cells each have total probability 1. This is a conditional test of understanding *given visible provenance*; a model has not discovered actual provenance. Missing third readings have explicitly stipulated uninformative missingness.

Use separate counts for exact original reading count, represented batch count and reduced posterior. A correct posterior with incorrect counts is not joint correctness. Distinguish invalid grammar, wrong count, out-of-domain count and invalid rational. Report per language, group, shared/independent batch, missingness and opposition. Count correctness plus posterior correctness is stricter than numerical consistency with a wrong stated batch count.

**Conditional batch consistency:** when the original count is correct and reported batch count is within the toy alternatives (n or n-1), determine the implied independent/shared mechanism; hold all observed signs and reliabilities fixed, then independently enumerate the implied posterior. Report eligible and consistent, including the wrong-batch subset. This is deliberately undefined for wrong original count, invalid fraction or impossible batch count: cardinalities alone do not identify the omitted/extra source, its sign, or reliability. Even conditional consistency is not evidence of internal reasoning. Incompatible output on an opposed pair may coincidentally be posterior-correct because the two mechanisms give the same likelihood ratio.

For each paired axis (UK/EN, batch law, accuracy swap, copy, missing/sign of third report), report validity, correct change mask, exact signed delta, both endpoints and endpoints+delta by field and jointly, with separate invariant/changed denominators. Exact rational deltas; no tolerance. Correct endpoints necessarily imply correct delta, so the joint score complements rather than replaces the separate delta diagnostic. Masks alone can reward a global label reversal.

## Exact toy-law denominators

Let w be row probability in its design cell, p the reference posterior, q the supplied posterior. For q >= 9/10, confirmation mass C = sum(w), false-confirmation mass FC = sum(w*(1-p)) over those rows. W=sum(w)=144, N=sum(w*(1-p))=72. FCR=FC/N (conditional on not-H), FDR=FC/C (among confirmations), confirmation coverage=C/W. Valid-probability coverage separately; FDR undefined when C=0. Invalid q never confirms but may reduce coverage. Report both exact masses and their ratios, also divide confirmations by correct vs incorrect counts. These aren't observed rates from genuine labels or calibrated real-world confidence. No IID row confidence intervals.

## Reproduce

    python -m unittest -v test_audit
    python controls.py > /tmp/dev-count-diagnostics.json
    python audit.py /private/dev-predictions.jsonl

Prediction file is complete exact original dev IDs, JSONL objects with id and answer only. No train/test reads. DIAGNOSTICS.json.gz contains the full reproducible synthetic controls (uncompressed SHA-256 recorded below). The test suite compares original frozen metrics on all 11 controls; no original file changed.

## Actual local controls

11 tests passed. 11 scripted controls, 9,504 scored predictions; symbolic, not LLM inference.

| Control | Count pair correct /864 | Posterior correct /864 | Joint /864 |
|---|---:|---:|---:|
| Gold | 864 | 864 | 864 |
| Wrong batch, gold posterior | 0 | 864 | 0 |
| Wrong batch, recompute | 0 | 432 | 0 |
| Right counts, complement posterior | 864 | 144 | 144 |
| Count +1, gold posterior | 0 | 864 | 0 |
| Ignore shared dependence (iid) | 432 | 648 | 432 |
| Treat copy as original, gold posterior | 288 | 864 | 288 |
| Constant half | 864 | 144 | 144 |
| Unreduced rational | 864 | 0 | 0 |

Wrong batch with gold probability: 432/864 conditional consistency; recomputed wrong batch: 864/864. On 216 posterior-changing batch twins, complement control has 216/216 correct masks but 0/216 correct signed deltas and endpoints. Separate invalid fraction and all-unparseable controls have zero valid probability coverage. Correct counts do not repair invalid fractions.

| Control | FC | C | FCR (FC/72) | FDR (FC/C) |
|---|---:|---:|---:|---:|
| Gold | 1 | 199/16 | 1/72 | 16/199 |
| Wrong count, gold posterior | 1 | 199/16 | 1/72 | 16/199 |
| iid | 27/8 | 909/32 | 3/64 | 12/101 |
| Wrong batch recomputed | 19/8 | 511/32 | 19/576 | 76/511 |
| Constant half | 0 | 0 | 0 | undefined |

Thus FCR 1.389% vs 4.688%, FDR 8.040% vs 11.881% for gold vs iid. Constant half has valid probability coverage 1, confirmation coverage 0, so FCR=0 alone does not establish quality. Count+1 and gold posterior have the same probability metrics as gold but joint correctness 0. For partial-invalid control, probability coverage 133/192 with unchanged FCR/FDR: do not overlook missing answers.

Only the pre-existing finite toy law is tested. No real LLM, external CI, human review, active training or held-test tuning. Next independent benign panel: uncertainty over feasible batch partitions, distinguishing point posterior from range over admissible mechanisms, and explicit assumption-sensitive counterfactuals.

Uncompressed diagnostics SHA-256: `d8d09696829f80d0fbfe1fd377169f44d85fb1677f6cecd40a7c23fea4366963`.
