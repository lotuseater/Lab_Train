# Civil probability premise traces with alternative batch partitions

Independent bilingual synthetic candidate in response to Sol board 4510 and previous 4366. Complements #208/#211 (one binary choice of first-pair dependence, exact counts) and #213 (uncertain vs undefined). No earlier data/scorer is modified. Only fictional school, museum, library and recreational mathematical probability exercises; no real source reliability, ethics of actual people, operational use, military data or decisions.

## Model

Three possible original sources A, B, C, each with a positive sign about H, a negative sign, or explicitly no observation. A later copy of one entry is optional; it is not a new original, even if it reports a sign. Times refer to the same unchanged item. H and not-H have prior probability 1/2. Every original draw has accuracy r (2/3 or 3/4), conditional on either alternative. In each declared batch, a fair coin independently chooses a common draw repeated across its readings or independent draws. Batches are conditionally independent given H or not-H; missingness is stipulated uninformative.

For a batch with observed signs x_i, let f_i equal r if x_i matches the hypothesis, and 1-r otherwise. Then the batch likelihood is (product(f_i) + common)/2, where common=f_1 for identical signs and 0 otherwise. Multiply over nonempty represented batches. Bayes with equal priors gives L(H)/(L(H)+L(not-H)). Marginalizing omitted readings is equivalent to restricting a batch to observed origins under this model. The independent oracle explicitly enumerates the mode bit and equiprobable wheel sectors separately for each batch and truth alternative. Fractions are reduced exact rationals.

Full partitions of three origins: all shared; each of the three possible paired batches plus a singleton; all independent. 16 declarations: all five singletons, every two-partition set (10), and the set of all five. Restrict each declared partition to origins with an observed result, remove empty blocks and duplicate restricted partitions. The declared models are alternatives, not equiprobable; a **range** reports min/max of the finite set of posterior values, not a claim that the intermediate values are attainable by a listed model. No averaging absent weights. A point can be identified even when the model is unknown, e.g. no observations or just one original observed.

Output five space-delimited fields: canonical original-sign trace (e.g. A+,C-); canonical deduplicated represented partitions (e.g. AC;A|C); accuracy fraction; lower and upper posterior fractions. Use none when no originals observed. The trace records relevant stipulated inputs, not a proof of the model's internal reasoning or a universally minimal certificate (some arithmetic cancellations make certain premises numerically unnecessary). Model choices and accuracy are explicitly declared, not inferred actual reliability. Independent score verifies each field and the conditional posterior under *the model's supplied trace*, including wrong but internally consistent traces.

## Independent design and checks

Eight authored story groups and 32 unique local notebook names, six language-paired form families; separate story/source/form inventory per split. Same abstract rule and local code alphabet intentionally shared. Fully crossed 27 sign assignments x16 model declarations x2 reliabilities x2 copy states x2 languages (3,456 rows per group). Source labels disjoint; copy origin varies by authored group rather than being fully crossed. Each fixed group/language/model/reliability/copy cell has all 27 sign patterns. No metadata or answer in the model input.

| Split | Groups | Rows |
|---|---:|---:|
| Train | 4 | 13,824 |
| Dev | 2 | 6,912 |
| Test | 2 | 6,912 |

16 deterministic gzip shards. 12 local tests PASS: all 27,648 finite text inverse + independent oracle checks, 864 abstract combinations, exact IDs, split disjointness, full factorial cell checks, deterministic compressed bytes, exact scorer and invalid/missing predictions. The 1,024 fixed-factor cells each contain all 27 sign patterns. Synthetic variants within 8 authored families are not IID. English/Ukrainian author review and exact paired semantics, no independent human bilingual review.

## Reproduction

    python build.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v test_build
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py > /tmp/partition-audit.json
    python score.py /private/predictions.jsonl --split dev

Prediction file must cover exact original IDs with id and answer. The scorer separates original-sign identity, represented partitions, reliability, exact lower and upper, full trace/joint, conditional self-consistency, invalid coverage, false point vs false range, and containment of the reference bounds. Counts by language/group, represented and declared model count, observations and copy. Counterfactuals: original sign changes, reveal missing signs, reliability, copy and language invariance, singleton-to-admissible-set model expansion. Expansion must contain the original model's posterior. Score both semantic endpoints, change masks and signed bound deltas; correct masks/deltas alone do not imply semantic correctness. No inference to actual human trust or decisions.

## Local controls and limitations

The scripted copy-as-new control intentionally emits an invalid extra D+ on copy rows, even copies of missing readings; it checks grammar coverage rather than simulating a genuine fourth draw. Other controls include wrong model with exact gold bounds, IID recomputation, first model, equal-weight average of unique induced models, sign inversion while retaining gold bounds, wrong reliability, missing-as-negative and constant 1/2. Scores are symbolic, not an LLM experiment. Weak word-NB fits train only per language and evaluates dev only; metadata-based modal bound predictor conditioned on declared model/reliability/copy but not signs also trained on train. No test tuning or human/remote CI/training admission.

Overlap audit at parent 2b78dc655f6de08153cd0b4871a2c7c4ec42a58c: all 27,648 new normalized prompts distinct, zero exact matches against 118,536 prior prompts from 127 pinned civil JSONL/gzip blobs. All 16 context strings and fixed 64-prompt sample (signs 0,1,missing or 1,1,1; model indices 0 and 15; r=2/3; no copy; all group/language) compared against all prior prompts: maximum word-five Jaccard 0 and .00574 respectively, no pairs >= .25. Lexical check not semantic deduplication. Earlier held prompts read only for overlap.

Test 6,912 rows: 5,504 determinate posterior points and 1,408 nondegenerate intervals. Among 4,752 rows declaring multiple models, 3,344 still yield points; 1,408 need a range. Of 10,800 model expansion edges, 3,488 change bounds and 7,312 do not. Every reference expansion contains the original point; all 3,456 copy pairs invariant.

| Scripted control | Correct trace /6912 | Correct bounds /6912 | Joint /6912 | Conditional consistency /6912 |
|---|---:|---:|---:|---:|
| Gold | 6912 | 6912 | 6912 | 6912 |
| Wrong IID model, gold bounds | 3072 | 6912 | 3072 | 4896 |
| IID recomputation | 3072 | 4896 | 3072 | 6912 |
| First possible layout | 4160 | 5504 | 4160 | 6912 |
| Average induced posteriors | 6912 | 5504 | 5504 | 5504 |
| Invert signs, gold bounds | 256 | 6912 | 256 | 1792 |
| Wrong accuracy | 0 | 1792 | 0 | 6912 |
| Missing as negative | 2048 | 2048 | 2048 | 6912 |
| Constant half | 6912 | 1792 | 1792 | 1792 |

IID, first-model and uniform-average controls collapse all 1,408 genuinely nondegenerate intervals to points. Wrong-IID-model/gold-bounds control gets both bounds on every expansion but 0/3,488 joint changed-bound pairs. IID internally consistent on every row but wrong trace on 3,840. Correctly recognizing an uncertain mechanism need not imply an interval if the result is identifiable; do not promote always-abstain. An equal-weight average of conditional posteriors is not justified by absent weights (nor necessarily by equal *prior* model weights, which data can update).

Train-only dev modal predictor without signs: 1,792/6,912 exact bound pairs. Train-only raw unigram NB: 480 original traces, 304 partitions, 3,456 accuracy fields, 1,841 bounds, 47 joint; valid complete 2,594/6,912. Weak lexical baseline is not a model-tokenizer or general shortcut proof. The explicit rule and finite templates provide scaffolding. No actual model runs or quality claim.

Uncompressed diagnostics SHA-256: `ac5d54ca0e41b347bbfdb39362319e687d066954a3365e85b40d2b44f7151649`.
