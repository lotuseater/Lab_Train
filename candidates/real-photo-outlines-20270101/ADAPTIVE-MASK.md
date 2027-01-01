# Point-preserving refinement after #470

BOARD 13544 and 13582. This is a CPU scoring option for point-authoritative masks. Use raw as the reference. Vision's #477 contrast gate and the unguarded multi-seed baseline remain reproducible in the contrast probe. No changes to KLT, training, encoder, background classifier, data splits or queue.

## Safety and scale

The Native comparison now checks the supplied point before and after either refinement. A missing raw anchor leaves the prediction unchanged for scoring and suppresses both edit files. It never inserts an isolated pixel or recovers a target from labels. Losing a valid point rejects the entire proposal. Other non-outline statuses bypass both filters. Corrupt frames or a failed executable stop evaluation so a failed experiment cannot look like a successful fallback.

Pass `--adaptive-refiner /absolute/path/to/adaptive-mask` to `compare-native-point-outlines.py` to use the C++23 prototype. Without that option, the point scorer uses multi-seed with the new anchor guard. The standalone filter gets only the decoded proposal, RGB, dimensions, grid and projected point. One subprocess per outlined row is for CPU evaluation. Do not infer serving throughput from it.

* Estimate thickness with 2A/P, where A counts foreground pixels and P counts exposed four-neighbor sides including the frame. For each axis, floor the minimum of 8 pixels, 20% of thickness and half the axis-specific codec pitch. A zero radius freezes that axis.
* Search isolated transitions in each row and column of the original proposal. Average signed RGB differences along a three-pixel tangent before taking magnitudes. Require a peak of at least 18 + twice the mean non-peak response, a gap of at least 6 + 20% of the peak over its runner-up, and half the peak on the center scanline. The two neighboring scanlines must agree on direction and to within one pixel. This measures local ambiguity heuristically, without model probabilities.
* Reject symmetric difference above min(0.08A, 0.18P × mean radius), perimeter growth above 10%, changes to foreground outside the anchor component, splits and merges into that component. These checks do not ensure correct semantic boundaries or preserve all holes. Raw fallback is byte-exact.
* A 50×50 square with a contrasting two-column strip loses 100 pixels and its selected point under the old rule (4%, IoU .96). Both guarded paths veto. A one-column correction within budget succeeds at the center and is vetoed at the strip. Tests also cover tied edges, insufficient resolution, invalid frames, disconnected masks and deterministic rectangular cases.

## Paired CPU results

Synthetic gold-codec responses on actual PNGs. Values within each metric are raw / original multi-seed / adaptive. F1 uses a three-pixel Euclidean tolerance. Applied counts are per target. Wins and losses compare photo-mean IoU against raw. Unchanged photos count as ties.

| Source | Grid | IoU | Boundary F1 | Applied | Wins / ties / losses |
|---|---:|---|---|---:|---|
| #467 | 24 | .85095 / .84579 / .85183 | .62369 / .60661 / .62882 | 10/28 | 7 / 6 / 1 |
| #467 | 48 | .91268 / .88343 / .91348 | .89849 / .73802 / .90212 | 15/28 | 9 / 4 / 1 |
| #521 | 24 | .85599 / .84856 / .85669 | .46116 / .48695 / .46527 | 8/65 | 7 / 57 / 1 |
| #521 | 48 | .91858 / .89021 / .91925 | .80001 / .66243 / .80365 | 23/65 | 19 / 42 / 4 |
| #521 | 64 | .93761 / .90191 / .93867 | .95338 / .73795 / .95368 | 35/65 | 26 / 30 / 9 |

Development comparison on #467 follows #477, one English row per target on 14 photos. The 24 grid is a matched downsample, distinct from #465. Before requiring neighboring shifts to agree, only 2/28 and 4/28 edits survived at 24 and 48, with mean IoU .85087 and .91294. The final version reduced perimeter vetoes from 24 to 15 and 18 to 11 respectively. At 48 two individual targets still lost IoU. The full 70-row EN/UK synthetic scorer kept 56/56 points, 28/28 pairs and 14/14 background abstentions. Mean spill fell from 519.5 to 506.8 pixels. All 70 non-EOS controls were incomplete. Both edit PNGs per positive passed stroke readback.

Frozen transfer on #521 uses one original packaged image and foreground point per source, before marker or view transforms. All 65 photo IDs are outside #467. No fitting or threshold changes on these sources. Across both probes, 250/250 initially correct anchor hits survived. One #521 24-grid proposal already missed the point. At 48 the transfer mean IoU delta was +.00067 (paired 95% bootstrap interval +.00025 to +.00116), boundary F1 +.00364 (+.00197 to +.00559). At 64 the F1 interval includes zero. At 24 the original method gained more F1 on #521 but lost IoU. See [full summaries](adaptive-results.json) for spill, vetoes, #477 gate, worst cases and exploratory percentile intervals (10,000 resamples of photos with replacement, seed 470, separately per grid). Grids reuse photos. No correction for multiple comparisons.

These small gains measure codec reconstruction. A trained model may supply a wrong object, noisy outlines or no point coverage. Compare frozen free responses, wrong-point and absent controls before changing defaults.

## Reproduce from repository root

Tested with GCC 14.2, Node 24.24 and Pillow 13. The two JSON probes also contain per-target decisions and scores.

```sh
set -eu
d=candidates/real-photo-outlines-20270101
tmp=$(mktemp -d)
exe="$tmp/adaptive-mask"
g++ -std=c++23 -O3 -Wall -Wextra -Werror -pedantic "$d/adaptive-mask.cpp" -o "$exe"
node "$d/test-adaptive-mask.mjs" "$exe"
python3 "$d/test-adaptive-scorer.py" "$exe"
python3 "$d/probe-photo-refinement-contrast.py" "$tmp/dev.json" "$exe"
python3 "$d/probe-adaptive-transfer.py" "$tmp/transfer.json" "$exe"
python3 "$d/summarize-adaptive.py" "$tmp/dev.json" "$tmp/transfer.json" > "$tmp/results.json"
cmp "$tmp/results.json" "$d/adaptive-results.json"
```
