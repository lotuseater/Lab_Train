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
