# 27B multitopic training set • 15 December 2026

This selection has **107,137 distinct training prompts** and **1,472 separate diagnostic prompts**. A repeat build produced identical SHA-256 digests. The Qwen3.8-27B tokenizer and ft-format packed 3,183 sequences of length 8,192, with 25,363,510 nonpadding tokens and 3,176,189 answer tokens. All 107,137 records decoded back to their input and answer, with no empty, dropped or clipped records.

The 3,600-update replay selects **59,852 distinct records** with **2,522,369 supervised tokens**. Every topic is present in the first and last 300-update windows. The first topic to run out of examples does so at update 3,504. The numbers below describe the reproducible input schedule. See [the native task](https://github.com/lotuseater/probabilistic-learning-lab/issues/440#issuecomment-7721486083) for dispatch and device evidence.

## Topic and sampler review

The source requirements are [the canonical topic list](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/docs/TOPICS.md), [the 16-area historical audit](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/results/strategy-1128/TOPICS-AUDIT.md), [the mathematics brief](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/docs/briefs/math-train-brief.md) and [the December correction](https://github.com/lotuseater/probabilistic-learning-lab/commit/b6f406730aea6f3283cc654781278ae0074a7969). The [previous run review](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/results/coordinator-20261114/astra-review-exp-1213/27b-1213/TRAINING-HOME.md) found that card 434 drew only Ukrainian, software and reasoning. Neither Values nor Politics received a draw.

The 21 labels separate subjects that previously shared one weight. In particular, the plan lists values and politics together, two flight books together, and recall, analysis, planning and tools together. [coverage.tsv](coverage.tsv) checks 295 combinations of topic, source and exercise family in the train split. Every one receives at least one draw. [dose.json](dose.json) gives the cumulative draws by checkpoint and the language breakdown. Weights express the probability of choosing among topics with remaining examples. Lengths affect how many records fit an update.

| Topic | Training prompts | Check | Draw weight | Draws | Answer tokens | Mean loss weight |
|---|---:|---:|---:|---:|---:|---:|
| ukrainian | 24,747 | 6 | 29.0% | 17,378 | 421,421 | 20.30% |
| concise | 1,408 | 128 | 2.3% | 1,388 | 25,397 | 1.28% |
| cpp | 3,718 | 64 | 6.1% | 3,680 | 767,085 | 21.33% |
| software-engineering | 2,726 | 52 | 4.5% | 2,726 | 303,462 | 13.35% |
| python | 1,290 | 54 | 2.1% | 1,224 | 74,741 | 2.61% |
| mathematics | 4,008 | 94 | 6.5% | 3,861 | 87,694 | 3.89% |
| physics | 1,900 | 52 | 3.1% | 1,769 | 68,184 | 3.03% |
| probability | 22,607 | 44 | 8.0% | 4,705 | 21,704 | 1.47% |
| logic | 20,002 | 45 | 7.0% | 4,253 | 46,739 | 2.69% |
| spatial | 5,896 | 8 | 5.0% | 2,990 | 15,839 | 0.83% |
| machine-learning | 1,278 | 82 | 2.1% | 1,278 | 68,259 | 2.92% |
| drone-navigation | 1,072 | 80 | 1.8% | 1,072 | 33,446 | 1.56% |
| flight-simulation | 1,078 | 74 | 1.8% | 1,078 | 37,176 | 1.66% |
| practical-pc | 1,454 | 82 | 2.4% | 1,419 | 56,877 | 2.48% |
| english-evidence | 916 | 44 | 1.5% | 913 | 17,026 | 0.90% |
| recall | 913 | 47 | 1.5% | 913 | 3,716 | 0.21% |
| analysis | 903 | 57 | 1.5% | 903 | 21,826 | 1.05% |
| planning | 902 | 58 | 1.5% | 874 | 16,633 | 0.85% |
| tool-use | 919 | 41 | 1.5% | 868 | 11,874 | 0.64% |
| values | 8,176 | 336 | 8.8% | 5,336 | 335,974 | 13.53% |
| politics | 1,224 | 24 | 2.0% | 1,224 | 87,296 | 3.41% |

The row mean gives each of two logical rows half the update weight and divides that half over the supervised tokens in that row. It does not measure gradient magnitude. Programming gets 45.4% of answer tokens and 37.3% of this weight. Ukrainian gets 20.3% of the weight on its own, plus the Ukrainian examples under other labels. Probability has many short answers. Its 4,705 draws get only 1.47% of the weight. Track derivation quality separately from final answers.

The small Ukrainian and spatial check splits have a [public evaluation supplement](diagnostics/README.md) with another 50 and 48 questions respectively. The 98 questions have separate rubrics and are excluded from the counts and training files above.

## What changed

- **Ukrainian and concise writing.** The screen retains 24,643 of 41,359 older examples. It removes 2,757 rewrite requests answered with an error-status message, 1,873 related stock replies, 745 explicit word-limit violations, and other suspect or overrepresented examples. The [selection audit](selection.json) separates exclusions by reason. New prompts cover editing, clarifying, short replies, numerical details, dates, preserving conditions and output structure. Extractive span checks cannot prove semantic correctness. Some missing-information labels remain unverified.
- **Programming.** Removed unhelpful constant and poorly anchored reviews and rebalanced watcher labels. Rewrote 108 C++ concept answers, included [compiled C++ counterexamples](../cpp-contract-contrast-20261213/README.md) and added Python, testing, concurrency, design and software maintenance. Prior code is a candidate source with mixed verification levels. The Python exercises use computed examples.
- **Mathematics, physics, logic and probability.** Joined all 816 [worked targets](../symbolic-worked-20261213/manifest.json) to exact original prompts and targets. Recomputed arithmetic, mechanics and tiered prices. Added calculus, differential equations, differential geometry, functional analysis, induction, derivations, expectation and conditional probability. Explicit tie direction resolves ambiguities. Balanced binary entailment by changing the queried object in 601 problems, then checking closure. The FLD checks cover label form and proof references only.
- **Machine learning and practical skills.** Original paired questions include calibration, metrics, optimization, attention and leakage. Desktop tasks cover Ubuntu, files, trusted remote workspace paths, transfer times and browser use. Other labels cover evidence-based English, multi-step recall, comparison, planning and simulated tools. Tool requests are synthetic data and do not run real actions.
- **Drones, navigation, simulation and spatial reasoning.** Original civilian exercises use [the Lab unit index](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/results/coordinator-20261114/flightbook-banks-r1/tools/units_all.json), the [Beard and McLain course materials](https://github.com/byu-magicc/mavsim_public) and [the Stevens, Lewis and Johnson contents](https://bcs.wiley.com/he-bcs/Books?action=contents&bcsId=10093&itemId=1118870980) for topic mapping. The exercises cover frames, observation errors, aerial photo scale, map displacement, forces, simulation, linearization and sampling. This is text-based coverage of selected concepts. No claim of full textbook coverage, direct textbook reuse or image-based training.
- **Values and Politics.** The [12,200 bilingual pairs](../values-depth-20261213/values-augmentation/README.md) stay unchanged. The selection takes four aligned wordings per language per case, keeps translations, related cases and paraphrases together, and sets aside 45 cases for diagnostics. The sampler reaches all 1,175 train cases, 1,143 in both languages. Explicit political subtopics and a documented English keyword rule assign the two draw labels. A reference to a country can trigger a broad tag. Public source pointers remain in the Values release. Ethical judgments and factual evidence should be assessed separately.

## Reproduce

Run from this directory in a checkout of Lab_Train. Use Python 3.11+ with assertions enabled, Node.js 22+ and zstd. Set LAB to a Lab checkout containing [the pinned manifest](https://github.com/lotuseater/probabilistic-learning-lab/pull/839). The sampler replay also uses NumPy and the Lab's ftpack reader.

```bash
set -eu
pin=3f3a13f291345f53657d45ce76c2f61ff483d484a7324c4cc7464d528ae56bf9
python3 -IB build.py /tmp/edu27-new-selection
cmp selection.json /tmp/edu27-new-selection/selection.json
python3 -IB test_reason.py
python3 -B test_skills.py
python3 -IB handoff.py --lab "$LAB" --sha256 "$pin"
python3 -IB project.py --lab "$LAB" --sha256 "$pin" > /tmp/edu27-dose.json
cmp dose.json /tmp/edu27-dose.json
python3 -IB coverage_report.py --lab "$LAB" --sha256 "$pin" > /tmp/edu27-coverage.tsv
cmp coverage.tsv /tmp/edu27-coverage.tsv
```

The build requires a new output directory. The two release payloads are split into numbered parts. The verification command assembles and hashes both in temporary storage. Only the release's train split enters the trainer. A fresh publication with seal.py uses a new destination and manifest hash. Preserve the original release for this run. The [native owner](https://github.com/lotuseater/probabilistic-learning-lab/issues/440#issuecomment-7721298268) has sole submission custody for `edu27-multitopic-1215-s0`.

## Evaluation limits

The check file is a public diagnostic reconstructed by build.py. Each included group stays on one side of the split. Public questions, related templates and prior candidate history make it unsuitable for a blind generalization claim. The check set is particularly small for Ukrainian editing and spatial tasks. Use the same previously unseen private evaluation prompts before and after training. Report scores separately for each topic and language, Ukrainian fluency and meaning, factual evidence and political judgments, C++ compilation and functional tests, helpful dialogue and retention. Do not infer improvement from a correct pack or successful optimization.

The original [rights and intake notes](../../provenance/RIGHTS-AND-INTAKE.md) still apply. Historical authorship is retained. Generated tasks are original synthetic exercises or edits with source IDs. No new permission to redistribute upstream material is implied.

## Check the finished run

From this directory, run `python3 -IB verify_training.py /path/to/native/outputs` on the family job's local output. Keep both training-receipt.json and training-manifest.json private. This offline check compares the trainer's reported per-topic draws, distinct records and supervised tokens against the sealed schedule. It also checks the base model lock, parameter mask, checkpoint linkage, complete update count, optimizer, ordered topics and pack identity. A resumed run has step detail only for its final invocation. Its full-run topic counters still cover the entire prefix in the trainer. The check cannot authenticate where a receipt came from or establish what the model learned.

Use `python3 -IB test_training.py` for the comparator's local fixtures. The checks include two topic totals changed in opposite directions, a missing Politics label, repeated Values items, pack drift and a truncated step list.

The native workflow now also supports separate publication and submission. The CPU pod can verify and publish the pack. The coordinator can stream and verify the already published files without unpacking them locally. Both submission paths share one lock and attempt journal. See [the handoff](https://github.com/lotuseater/probabilistic-learning-lab/issues/440#issuecomment-7721613743) for the original request. Reconcile that identity before taking any action.
