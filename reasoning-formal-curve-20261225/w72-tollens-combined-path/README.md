# W72 tollens + conjunction + broken path bank

BOARD 11055: matched 2,100-update CPU study of #365 + 2,000 fact cuts with and without #366 finds original held path accuracy .670/.711 -> .825/.907, while crossed and both dev sets remain 1.00. This bank packages the winning data mix, not a new label source or training result.

Build: exact concatenation of the three source gzip members, in order: tollens 11,742, conjunct-gap #365 2,304, path-break #366 2,560 = 16,606 rows (2,860 worlds). The Stage A reader uses gzip -dc (which reads all members), tested here on the full bank. Each scoring file remains byte-identical to its source; dev 1,302, held_tollens 480, held_tollens_path 97, crossed 768, supdev 576, pathdev 640. All 20,469 answers checked independently by Horn feasibility; no train/scoring overlap of row ID, world ID or normalized prompt in any split. No change to previous banks. Reserved old held path controls and crossed held are unseen worlds, not unseen premise kinds after these supplements. Train only train; score all six splits separately. Use a separate catalog registration for Stage A, with both arms fact cuts and matched steps as requested. No GPU/model qualification here.

Rebuild with `python build.py /path/to/Lab_Train /tmp/combined` against source commit 34f49470; validate the manifest source and output SHA-256s.
