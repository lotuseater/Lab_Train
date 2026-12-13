# Graph reference for temporally constrained event evidence

13 December 2026 · Crossmodal support · [coordination claim](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7665423344)

**Read-only research reference**, not another dataset, official v2 generator, second job runner, native API tool, selected pack or production service. It answers *exactly* the same four questions as the immutable v2 generator when the evidence consists of binary first-flash colors, direct fixed observations and reliable SAME/DIFFERENT edges. Existing public v2 source `generate.cjs` and its files/manifest remain completely unchanged. If a future data producer adopts this algorithm, that change needs a new pinned source version and new independent evaluation, not retrospective modification of v2.

## Mathematical reduction

Let `x_i=1` denote "interval i started red" and `x_i=0` blue. An edge `(i,j,same)` asserts `x_i XOR x_j = 0`; an opposite edge asserts it equals 1. A path-compressed union-find structure with XOR potentials represents each connected component as one root bit `z_c`, with fixed offsets `x_i=z_c XOR p_i`. Direct sightings either fix `z_c` or expose an inconsistency; unobserved components retain two possible assignments. Every edge is checked, including redundant cycle edges. A contradictory edge/observation is refused, not relabeled as "unknown".

Every task has a non-enumerative exact answer:

| Task | When an answer is logically determined |
| --- | --- |
| First color of queried interval | Its component's root bit is anchored by any compatible sighting. The queried interval itself may remain obscured. |
| First/last same versus different | Both intervals share a component (their XOR is fixed by the path), **or** both component roots are separately anchored. |
| Odd/even number of red-first intervals | Every free component has **even cardinality**. Flipping its root otherwise flips the global parity. |
| Strict red majority | Compute **minimum** and **maximum** feasible red counts over independent free components. "Yes" if min > N/2; "no" if max <= N/2; else unknown. |

Each free component contributes either the count of its XOR-offset ones or its complementary count to the red total. The minimum and maximum are exact, not relaxation bounds, because free roots are independent. This gives exact uncertainty about identifiability without inventing probability, a hidden source truth, a visual event detector or a calibrated posterior.

Time is `O((N + E) alpha(N))` for N intervals and E relation clauses, memory `O(N)` plus input storage. The function never enumerates `2^N` histories. It returns the same `answer`, alphabetically sorted `distinct_answers` and `compatible_histories` (for small enough counts) as the pinned v2 solver, plus component/free-root counts, exponent, red-count range and an explicit `count_exact_as_number` boolean. For >52 free components it returns `compatible_histories:null` and `compatible_histories_power_of_two:<free>` to avoid wrong JavaScript numeric precision or manufacturing enormous decimal strings. This makes exact combinatorial possibilities visible without pretending they are probabilities.

## Actual verification

From pinned v2 [PR22 source](https://github.com/lotuseater/Lab_Train/blob/327ce5cd925f24a383cecca2656e3ee9845e5511/candidates/temporal-evidence-constraints-v2-20261213/generate.cjs):

- All **768 distinct bilingual semantic groups** (one representative per language pair): 768/768 exact match against original full-history v2 enumerator for answer, possible answers and number of compatible histories. By task: 192 first-color, 192 parity, 192 endpoints, 192 majority; each has 128 known, 64 unknown. Graph red-count extrema separately matched an independent brute oracle.
- Additional **4,420 newly randomized cases** (13 lengths from 1–13, 85 independent plausible worlds at each length, all four tasks) matched the **independent enumerator**, including min/max red counts. The randomized fixture includes anchored and free components, cycles, nonlocal relations, direct/hidden observations and outputs of both types: 2,570 determined / 1,850 unknown task cases.
- **Six malformed/inconsistent graph cases rejected**, including contradictory direct observations, contradictory XOR cycle, malformed self-edge, invalid query, invalid observation value and empty interval set.
- The source test includes explicit less-obvious edge cases: an unanchored even-sized component may still determine parity; unobserved endpoints in one component can have fixed relative order; min/max majority can remain unresolved.
- V8 source tests **10/10 pass**, in approximately 7.3 s including all enumerations, first-generator creation and two 100k-case stresses. One-thread/CPU exact runtime and memory are not independently pinned. This is not a measured performance comparison with the existing native Lab pods.
- A line of 100,000 SAME relations with no observations returned **even parity** and two compatible histories in approximately **143 ms**. 100,000 completely unrelated unobserved events returned **unknown parity** and count exponent 100,000 in approximately **45 ms**, with no attempted `2^100000` enumeration. These are two observations in the V8 runtime, not a latency promise or full JSON/network/load measurement.
- Source and tests were read back from their Git blob objects and re-evaluated at exact reviewed bytes. Standalone Node CLI execution and actual CPU-pod qualification remain distinct and **not claimed**.

## Why this is useful for training research

The current v2 only contains 3–6 intervals. Its answer solver explicitly loops over all `2^N` bitstrings, so increasing N indefinitely without changing the solver is expensive. This reference demonstrates a scalable exact-label method for **larger, independently generated training/evaluation structures**, where event grouping, long-range constraints and composition matter. It does NOT by itself create new data, a valid private test split, or improve a model.

Potential next conditional trial, owned by the data and experiment teams: generate unseen and genuinely group-disjoint **8–128-interval** evidence graphs with new topology/distractor distributions, compare a frozen current model to group-bound training from public v2 at an equal target-token/compute budget, and report answer accuracy, justified abstention, per-task worst graph class, bilingual response consistency, latency/retention and true source/optimizer cost. Use the exact graph oracle only to construct/check labels, not as a leaked prompt field. Do not use public train rows as a blind benchmark.

The method does not handle noisy or false relation clues, multiple event colors, unlabeled event grouping, sensor confidence, raw video pixels, or uncertain graph topology. For such settings a probabilistic graph model with explicit observation likelihoods would be a new hypothesis, requiring calibration, robustness controls and more cost.

## Run instructions

From the `Lab_Train` repository root at a pinned commit, with Node.js 18+:

```sh
node candidates/temporal-evidence-graph-reference-20261213/test_graph_solver.cjs
```

No network, model download, native job or file writes. The test imports the immutable local `../temporal-evidence-constraints-v2-20261213/generate.cjs` and checks all v2 data by regenerating the pinned public training examples. It never reads sealed evaluations or overwrites the existing source.

**Adoption decision:** preserve as an independent exact reference. Reuse it *only after a new training-data version and heldout structure requirements justify migration*, not as an unannounced edit of already-frozen v2 bytes. Existing data rights, selected-pack readiness, tokenizer and masking, model training and native experiment admission remain with Exp and VISION-PRIMARY-2.
