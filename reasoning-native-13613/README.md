# Native reader qualification 13613

Evaluation only. Never add these groups to training. CC0-1.0.
Run `python3 build.py BANK`, then `python3 verify.py BANK /path/to/solve_fields`
using the lab #6444 formal solver. Hashes refer to decompressed JSONL.
The verifier also checks prompt overlap against other splits already in BANK.

Six paired splits of 64 EN/UK rows share 16 groups, with two queried people
and opposite rule signs. Direct and front use familiar question forms,
novel changes the form. Missing asks about an absent trait, contrast also
mentions the common conclusion, partial substitutes an unrelated fact.
All three should answer unknown. The independent seed and vocabulary
do not remove the structural similarity to #478 and #479. Do not treat
translations or prompt variants as independent samples.

## W72 evaluation twin

The Native B2 bank formal-v1-w72-trait uses w72-trait/ only for evaluation
of saved W72 readers. Training, digits, held_all and other are identical
to W72. The replacement files use the original #480 ID and group, and
add panel and a split-local index. Each contains 64 answerable rows,
then their 64 unknown controls in the same order.

|Native split|First half|Second half|
|---|---|---|
|dev|direct|missing|
|words|front|contrast|
|long|novel|partial|

These split names are transport slots. In particular long does not measure
length generalization. Aggregate by panel and group. Never combine these
with #480 as independent observations. Rebuild with Python 3.11+
using `python3 twin.py NEW_DIRECTORY` with the W72 tree present. Gzip
headers can vary across Python versions. Native uses the committed bytes.

## Direct questions without proof

After build.py, run `python3 direct_unknown.py BANK /path/to/solve_fields`
to add two optional evaluation splits of 64 rows each. The direct and
fresh badge questions used in reader evaluation only have true/false
labels. These controls use the same direct wording when proof is missing.
Gap asks for a trait absent from the graph. Broken asks about a conclusion
where the queried person's starting fact no longer supports the rule.
These are rephrasings of missing and partial. All 128 labels are unknown.
Keep the shared groups held together, including translations. Never train
on these rows. The original six splits and W72 twin remain unchanged.

Decompressed SHA256 with Python 3.12:

    7ec8442f51ee49123d7eceadbc04ae350d1e005dc7d075e4c674a835b241fa7b  gap.jsonl
    d1a7b34b5f47cc301748f28a24e24f774ca97db95e0bd487c9bd1127fddbb2f6  broken.jsonl

## W72 gap read-only twin

Run `python3 gap_twin.py /path/to/solve_fields NEW_DIRECTORY` with
Python 3.12. Native uses the committed compressed bytes. This optional
evaluation twin preserves the W72 train digest and replaces the two
unknown halves in w72-trait. Dev holds direct then gap. Words holds front
then broken. Long stays novel then partial. The same 16 groups recur
across panels. Use the panel field to count them. No rows are new
training examples. Never combine the twins as independent evidence.
