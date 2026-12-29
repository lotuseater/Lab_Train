# Dated binding: small Stage C Native diagnostic (all evidence)
 
Candidate immutable materialization of the established Learning Lab tiny-host dated binding experiment, not a new or independent quality benchmark. This bank is for paired measurement of dated encoder caching and later memory binding work. It uses the unredacted all route, not the literal subject cue. 48 train, 16 dev (held Ty/Di), 16 words (seen recombination Bo/Ed), 16 long (Ty/Dira name length), 16 other (held Ka/Ru). The split names match the existing Stage C native contract. Every source log has two queried people, corrected counts and withdrawals; a fixed three-pen addition and a distractor. Values are only 2/4; unknown is explicit. Gold answers are 6/6/4 per 16-row split.

The current prompt's formal record is a count update and question, not the historical initial holding. Gold answer text is computed from the dated history plus that update; the current-record-only specialist cannot supply the missing historical fact. Do not treat the formal specialist accuracy as a complete-history oracle or train a conflicting isolated specialist answer target. Use an already trained Stage C parent and record_weight=0, paired identical training/evaluation settings, same seed, same bank and correct dated mode. This is a diagnostic of an architecture with external deterministic observation cutoffs, not evidence of general reasoning, date inference, arithmetic transfer or free-form answer quality.

Source: lotuseater/probabilistic-learning-lab at 7b4211f4870d700b93f021ca425fb91fc28954e4, results/dated-episode-twins-1228/binding.cpp (Git blob d9b6a109def5336a3d1e409a02c7a5cfcc0c10aa), replay.h (2ac0dc3c44ba0a37fb5306df9332986b60036bb9), and BINDING.md. Compile the exact C++23 generator there; `binding train all`, `binding dev all`, `binding seen all`, `binding long all`, `binding other all` respectively. Gzip each output using gzip -n -9. Run python3 verify.py. No original control cases changed. The independent verifier resolves the latest observed assertion, withdrawal and valid-time interval, derives every answer, validates layout and excludes complete-row repetition across splits. Records are structurally related across splits; not independent held generalization.

All compressed file SHA256:
deac400dcbbb3f0d07ee2e2ef9e39a2354d0538ef77cfffa0945b2ecaba8aa0d  data/dev.jsonl.gz
0f7ac9216c831d0b6ca49b35d676d21d0a2c6161c8656cce9a75077c9f9f8b59  data/long.jsonl.gz
b4c7904dc0b825d1897a133d759b1e407e247d3425dc9008e219f7e8df764e63  data/other.jsonl.gz
d309e94498e841de46a1839f54ee7c7141353eb0d1d8943f5812e886570ba549  data/train.jsonl.gz
3f778dcae61cdc93a89bb68a621cd5664e8117fb76c5b443908935e54d998a77  data/words.jsonl.gz
