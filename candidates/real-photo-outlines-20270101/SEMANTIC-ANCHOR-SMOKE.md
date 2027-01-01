# Public 2B/9B anchor-effect smoke on #455

Qwen3.5 public 2B and 9B GGUF shared the pinned llama.cpp b13880, CPU, Q4_K_M weights, F16 projector, deterministic decode and seven English held requests. These cover four independent photos. Both models read the same original PNGs with the exact #455 referring expressions. Five requests have positive targets. Four of those form two same-photo pairs from independent photos. One photo-swap negative and one ambiguity case are tracked separately. No case was used for training.

Stage one generated a point or abstention without an anchor. Stage two asked for an explicit native box and used the same suffix with a null, own, gold, same-photo wrong, or misleading candidate point where available. The suffix states a hint may be wrong. This is a prompt-hint experiment. The Combined model will need an actual internal anchor route. The box scorer uses human target masks, the original-frame coordinate transform and a three-pixel Euclidean boundary F1. KLT and refinement were off throughout.

| Four same-photo positive rows | 2B mean target IoU | 9B mean target IoU | 2B both-correct pairs | 9B both-correct pairs |
| --- | ---: | ---: | ---: | ---: |
| Null | .693 | .721 | 2/2 | 2/2 |
| Own observed point | .657 | .727 | 1/2 | 2/2 |
| Gold point | .666 | .713 | 1/2 | 2/2 |
| Same-photo wrong point | .688 | .722 | 2/2 | 2/2 |

Both models had zero donor wins in the four wrong-point rows. Unassisted stage-one points hit 4/5 positive masks at 2B and 5/5 at 9B. Neither model abstained on the two unassisted negatives at either stage. The 9B withheld a box on the absent request with misleading point; 2B still marked something. One such reversal does not qualify absence behavior.

On this pilot, a point prompt did not reliably improve geometry or redirect it. Retain the null-hint baseline and require a structured anchor intervention to demonstrate an actual edit dependence before investing in joint training. Track absence and ambiguity as independent supervised outcomes. Use independent source clusters for larger intervals; no inference about Combined 9B or general causal value follows from these four paired rows.

- [Public 2B Actions run 53113485361](https://github.com/lotuseater/Lab_Train/actions/runs/53113485361)
- [Public 9B Actions run 53112531595](https://github.com/lotuseater/Lab_Train/actions/runs/53112531595)
- Model revisions, weight/projector digests, raw outputs and row scores are in `semantic-anchor-smoke-receipt.json`.
