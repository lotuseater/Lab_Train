# Checked reasoning bank and bilingual exercises · 20 December 2026

Two independently usable candidates for the specialist. The original [worked-v2](../reasoning-worked-v2/README.md),
[structural supplement](../reasoning-structural-candidate-20261218/README.md), crossed public development set,
token IDs and 27B education release retain their original identities.

| Output directory | Train | dev-select | dev-unseen | Purpose |
|---|---:|---:|---:|---|
| `checked` | 33,442 | 1,200 | 413 | Revised selection of worked-v2. Use in place of the original for a clean comparison. |
| `supplement` | 7,584 | 2,256 | 0 | New problems with worked answers and matched changes. Keep its diagnostics separate. |

## What changed in worked-v2

The source contains 36,309 rows. Exact normalized prompts and source clusters are separate across
training and evaluation. The same calculation can still occur on both sides.

* **Lights and Bayes.** Of 98 development questions, 97 have an equivalent training calculation.
  For example, asking for the prior of one light can look like a new problem if unused downstream
  lights have different names and rates. The check keeps the queried light, reported states and
  all their ancestors. It permutes names and parent axes while preserving the complete conditional
  tables. There were 67 common numerical graphs among 420 training and 68 development graphs.
  The new selection removes 1,204 training matches and 44 siblings in those clusters. It keeps
  1,252 training prompts covering 352 numerical graphs, with zero shared graphs under this test.
  All 849 prior-only training cases in this writer had a match. Consequently the selection
  emphasizes conditioning and reduces the source's training weight.
* **Other probability.** Six training rows matched held-out calculations. Four used equivalent
  prior odds, one used complementary binomial indices and one used proportional counts within
  the conditioning event. The keys in [probability.py](probability.py) are family-specific.
  All four overlapping keys are absent from the revised training split. Related templates remain.
  Some equivalent exercises also occur within the two original development splits. Preserve
  the original rows and avoid treating those scores as independent confirmation.
* **Prompt clarity.** 1,252 lights, 4,515 spatial and 1,989 tariff prompts now request working
  followed by the specified final line. Previously some explicitly asked for only a digit or word,
  while their targets showed multiple steps. In 66 Ukrainian prompts the question now explicitly
  conditions on observing a parcel wrapped in paper. The answer, writer, licence, source,
  original pack identity, cluster and order of all retained records are preserved. Changed
  prompts get new IDs and hashes with `parent_id` and `parent_question_sha256`. Every held-out
  record remains byte-identical, including original format limitations.
* **Coverage of the checks.** All 2,598 lights solutions passed exact full-joint enumeration,
  intermediate weight and rounding checks. All 1,041 other probability solutions passed
  independent exact calculations. All 1,259 non-FLD logic examples passed their template-specific
  truth-table, certificate or proof checks. FLDx2's 8,376 answers passed step-reference and
  terminal-marker checks. Their natural-language implications still require semantic review.
  This audit does not certify unrelated arithmetic word problems, spatial or tariff semantics.

The [exclusion log](data/excluded.jsonl.gz) names each omitted training ID and reason.
[REPORT.json](REPORT.json) records checks, counts, source identity and uncompressed output digests.
The builder authenticates both the original manifest and decompressed payload. All source
licences and attributions remain those of worked-v2. The new problems are original Lab synthetic data.

## New English and Ukrainian exercises

| Family | Train groups / rows | Public groups / rows | What the paired changes test |
|---|---:|---:|---|
| Two paths with a rule withdrawn | 144 / 1,152 | 48 / 384 | Exchange the destinations of two wires or delete a different rule. The public graphs add redundant cycles. |
| Three-way entailment | 96 / 576 | 24 / 144 | For the same hypothesis, change the wiring to prove it, disprove it or leave it undecided. Public paths have another layer. |
| Two draws from a hidden box | 270 / 4,320 | 60 / 960 | Predict an ordered outcome or infer the chosen box. Compare returning a bead with setting it aside. The public split reserves boxes of size eight. |
| Copying followed by selective recording | 48 / 1,536 | 24 / 768 | Independently vary the copying rate and both sign-specific logging rates. Keep all cases with a given pair of test A rates together. |
| **Total** | **558 / 7,584** | **156 / 2,256** | **3,792 train and 1,128 development rows in each language** |

In the original FLDx2 rows all 4,250 positive and 4,126 negative verdicts are determinate,
despite the third answer option. The new three-way groups include explicit opposing models for
underdetermined cases. In the earlier Python probability supplement all 3,840 posteriors rose
above their prior. The new two-draw training questions give 972 decreases, 216 unchanged
posteriors and 972 increases. For different colours, replacement changes the likelihoods
by the same factor in both boxes, which cancels from the posterior.

With selective recording, missing B can carry information even after observing A.
When both signs are recorded equally often, test C and the copying rate cancel from the update.
Holding out only a C-rate pair therefore let simpler calculations recur. Instead the public
split holds out A rate pairs (6/10, 3/10) and (8/10, 1/10) for every prior and C setting.
An independent enumeration checks the printed probabilities and disjointness of exact triples
and posterior values for this family.

[Historical probes](LEGACY.json) reproduce two shortcuts on the earlier crossed public set.
Local endpoint information predicts 256/256 logic answers without reading which rule is removed.
A generator-specific numeric pattern and the daytime route letter recover 256/256 probability
answers without reading the route definitions or the fresh rates. These are constructed rules.
They do not establish that a trained model uses them. The new path quartets force opposite
post-deletion outcomes even with identical local deletion information. They also force opposite
outcomes under identical full premises when the choice of deleted rule is changed.

## Reproduce

From this directory, using Python 3.12 and its standard library, with a new output directory:

```sh
python3 -B -m unittest discover -v
python3 -B build.py --out /tmp/checked-reasoning > /tmp/checked-reasoning-report.json
cmp REPORT.json /tmp/checked-reasoning-report.json
```

Without `--out`, the command rechecks the source, report and compressed files without writing a bank.
The materialized [training exercises](data/train_candidate.jsonl.gz) and
[public development exercises](data/public_dev.jsonl.gz) include diagnostic metadata.
Only `problem` and `answer` are prompt and worked target. Withhold answers at evaluation.
The builder converts them explicitly to `prompt` and `answer` in the separate `supplement`
bank. The two bank directories each contain `rows-00000.jsonl` and `MANIFEST.json` for
[bank_ids.py](https://github.com/lotuseater/probabilistic-learning-lab/blob/b3805ed8ee5e2e3c64f0c1de10d9259e41ce8d30/tools/lab-jobs/kinds/glue-net/code/bank_ids.py).
The Lab row reader accepted both exports. Tokenization, length limits and answer masks must
be rechecked for new model-specific ID files.

Reproduce the optional historical comparison with Node.js 24 and Python from here:

```sh
set -eu
d=$(mktemp -d)
old=../reasoning-structural-candidate-20261218
python3 -B "$old/audit_exports.py" --original-bank ../reasoning-worked-v2/rows-00000.jsonl.gz --out "$d/base"
node "$old/crossed-controls/crossed.cjs" export "$d/first"
node "$old/crossed-controls/expand-train.cjs" export "$d/first" "$d/crossed"
python3 -B audit_legacy.py "$d/base" "$d/crossed" > "$d/report"
cmp LEGACY.json "$d/report"
```

The comparison found zero exact normalized prompt matches against the 23,808 earlier Python and
6,656 crossed records. Normalization folds Unicode compatibility forms, case and whitespace.
It cannot exclude semantic overlap or inspect private tests. These public controls share templates.
Keep related views together, report by group and family, and compare at matched supervised-token
budgets. Concatenating every supplemental view would substantially change the mix.
No existing training run or sampler is changed. Model improvement remains unmeasured.
