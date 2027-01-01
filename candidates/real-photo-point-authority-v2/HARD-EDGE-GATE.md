# Background gate with hard training photos

Freeze the Qwen image tower and fit the #530 gold-only mask head with its
original #513 recipe. Use the same predicted mask in every arm. The
original gate reconstructs the five #519 members. The three new gate
arms each fit 95 source photos and use the same architecture, threshold,
300 updates and 32 draws per update, with 16 foreground and 16 background
draws. Each step samples sources uniformly, then samples available views
within source and label. The gate's normalizer weights each source and
each label equally and uses training rows only.

- Old uses the first 95 #513 sources in SHA-256 order of prefixed source ID.
- Hard uses all 95 #534 sources.
- Mixed uses the first 47 #513 and first 48 #534 sources in that same order.

These are comparisons of data recipes at matched source and optimizer
budgets. The recipes differ in category coverage, view construction and
negative selection. The original ensemble is a continuity check and uses
its own training budget. See [the #534 data notes](../photo-hard-edge-train-v1/README.md)
for exclusions from downstream Open Images test evaluation.

The same #521 coordinate-matched held panel is scored at the existing
zero logit threshold. No held keys are read until both seeds' predictions
are fixed. The 65 source clusters contain eight reciprocal pairs each.
Report exact-mask success, acceptance, false selection, and joint paired
success. A new independent panel is needed before drawing generalization
conclusions. #501 held is unopened.

| Recipe | Accepted foreground /520 | Correct masks /520 | False /520 | Both /520 | IoU | AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| edge95 | 258 | 72 | 32 | 66 | 0.1929 | 0.839 |
| mixed95 | 326 | 102 | 46 | 86 | 0.2639 | 0.8459 |
| old95 | 384 | 104 | 164 | 44 | 0.3041 | 0.7768 |
| original | 390 | 106 | 196 | 34 | 0.3095 | 0.7734 |

Paired source-level differences vs old95, in percentage points. Bootstrap 10,000 draws of 65 sources as in [the held gate report](BACKGROUND-HELD.md).

| Recipe | Outcome | Difference | Lower | Upper |
| --- | --- | ---: | ---: | ---: |
| edge95 | both | 4.23 | -1.15 | 10 |
| edge95 | false | -25.38 | -34.23 | -16.54 |
| edge95 | correct | -6.15 | -10.77 | -2.31 |
| edge95 | accept | -24.23 | -36.54 | -11.54 |
| mixed95 | both | 8.08 | 3.46 | 13.46 |
| mixed95 | false | -22.69 | -30.77 | -15 |
| mixed95 | correct | -0.38 | -1.54 | 0.77 |
| mixed95 | accept | -11.15 | -18.85 | -3.85 |

| Recipe | Family | Sources | Both correct | False | Foreground accepted | Correct masks | IoU |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| original | animals | 41 | 26 | 116 | 248 | 84 | 0.3462 |
| original | buildings | 4 | 0 | 24 | 24 | 2 | 0.2258 |
| original | made objects | 20 | 8 | 56 | 118 | 20 | 0.2511 |
| old95 | animals | 41 | 38 | 86 | 240 | 82 | 0.3349 |
| old95 | buildings | 4 | 0 | 16 | 24 | 2 | 0.2258 |
| old95 | made objects | 20 | 6 | 62 | 120 | 20 | 0.2568 |
| edge95 | animals | 41 | 52 | 2 | 128 | 54 | 0.1778 |
| edge95 | buildings | 4 | 2 | 6 | 18 | 2 | 0.1517 |
| edge95 | made objects | 20 | 12 | 24 | 112 | 16 | 0.2322 |
| mixed95 | animals | 41 | 72 | 8 | 212 | 80 | 0.3029 |
| mixed95 | buildings | 4 | 0 | 16 | 24 | 2 | 0.2258 |
| mixed95 | made objects | 20 | 14 | 22 | 90 | 20 | 0.1915 |

[CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53164231364) and [per-source JSON](hard-edge-gate-results.json).

## Decision

The mixed gate produces fewer false selections and more fully correct
pairs than old95 with nearly the same correct-mask count. It accepts 58
fewer foreground prompts per 520 and lowers mean foreground IoU.
Training on hard-edge photos alone rejects many additional correct
foreground masks. Use the mixed recipe as the next fixed candidate and
retain the unrestricted raw mask as a diagnostic. Verify the trade-off on
new held sources and in Combined before changing a default.
