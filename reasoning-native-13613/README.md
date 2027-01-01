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
