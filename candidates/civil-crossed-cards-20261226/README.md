# Fully crossed bilingual arithmetic cards — independent foil

Responds to Hope board 4492. This is a separate candidate, leaving Lab_Train #210 and all its scores frozen. Fictional civil education and abstract signed-integer exercises only. No inference about real sources or decisions.

## Design

Two local cards define P and Q separately. Twelve operand case types: equal positive/negative, both zero, one zero on either side, opposite sign in both orders, unequal positive/negative, missing-left with zero, missing-right with nonzero, both missing. Undefined is not zero (including multiplication by zero). Cross **all 12 x 12** card case assignments, 3 operations, 2 target cards and 2 expression orders. No shift-based coupling. Eight newly authored bilingual groups, 16 source labels, 6 paired-language form families, and 32 nonzero magnitudes disjoint across splits (54–85, also separate from #210). Held magnitude range is larger. Shared arithmetic rule, finite templates, and same cases intentional; variants not independent observations.

| Split | Story groups | Rows | Fixed group/lang/target/orientation/op cells |
|---|---:|---:|---:|
| train | 4 | 13,824 | 96 |
| dev | 2 | 6,912 | 48 |
| test | 2 | 6,912 | 48 |

Each of the 192 fixed cells has exactly one example of every target/foil case pair. Consequently exactly 12 equally likely target cases for any foil case, within **each** cell. The exact text after redacting the entire target card line is identical for all 12 target cases in each fixed-foil cell (2,304 distinct redacted contexts). This also fixes the full conditional target operand/result distribution, not merely the case-type margin. Foil remains plausible; when both cards have all-zero or all-missing values the selected values may legitimately coincide. Source choice may be unidentifiable from output in those specific cases, so report constant vs changing target twins separately.

All 27,648 prompts validated by independent finite text parsing and independently classified case types; repeated-addition multiplication oracle. 13 tests PASS after correcting a test-only lookup typo. Unique normalized prompts 27,648; audited 111 pinned prior corpus blobs / 90,888 prompts at 5deaaa6b8b7f2f82447b47e073fe7d058f04f204; zero exact normalized matches. All 16 context strings and a fixed 64-prompt sample (case A in 0/2/5/9, B=7, subtraction, target A, P first, each group/language), against all prior prompts: max word-five Jaccard 0 / .04202, no >=.25. This is not semantic deduplication. Train-only baselines below read #210 train/dev (9 source pins), not #210 test for fitting or evaluation; earlier held prompts read only for overlap audit.

## Train-only redacted audit

Train and dev target lines completely removed (including undefined wording); only foil, context and query retained. Old redacted parser is run separately with pinned sources. Categorical modal predictor fits only train on op/target/orientation, with and without **visible foil case** inferred by finite parser; deterministic string sort on ties. Raw redacted lexical NB is fitted per language on train, no metadata. No model tokenizer or actual LLM. Report exact target-case label and scalar type (undefined/zero/nonzero), not numeric accuracy.

| Predictor | #210 dev target case | #210 dev scalar type | New dev target case | New dev scalar type |
|---|---:|---:|---:|---:|
| No foil | 144/1728 (8.33%) | 864/1728 (50%) | 576/6912 (8.33%) | 3456/6912 (50%) |
| With parsed foil case | 864/1728 (50%) | 1080/1728 (62.5%) | 576/6912 (8.33%) | 3456/6912 (50%) |
| Redacted word NB | 150/1728 | 864/1728 | 576/6912 | 3456/6912 |

Thus the structural foil shortcut is removed by construction and confirmed on dev. The lexical baseline has weaker access to the old shortcut; its low accuracy did not disprove the leak. The proof is conditional on this balanced finite design, not on arbitrary natural distributions.

## Endpoint controls

Exact scorer reports first/second/result, selected pair, joint, own consistency and invalid/undefined/zero confusions. Pair axes: target, language, expression order, operation (all three unordered pairs), and 12-cycle mutation of each card's case (each cycle edge recorded once; distinguish selected vs foil). Signed numerical deltas, distinct undefined transitions, change masks, both endpoints jointly. The full-factorial margin proof covers **all** foil changes, not just cycle edges used in scorer. Correct masks/deltas alone may reward constant or reversed outputs.

Test symbolic controls (6,912 rows from two authored groups, not LLM):
| Control | Correct scalar | Joint | Both endpoints+delta on 6,912 foil edges |
|---|---:|---:|---:|
| Gold | 6912 | 6912 | 6912 |
| Reversed operands then calculate | 5760 | 2304 | 2304 |
| Wrong card then calculate | 896 | 144 | 0 |
| Missing treated as zero | 5184 | 5184 | 5184 |
| Zero treated as missing | 5184 | 4608 | 4608 |

Wrong card is internally arithmetically consistent 6912/6912, but spills into the answer on 6912/6912 foil edges. Reverse control has 3456/3456 correct orientation change masks but 1152/3456 correct joint endpoints+delta. Do not interpret legitimate equal/zero/undefined outputs as proof of correct card binding.

## Reproduce

    python build.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v test_build
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py > /tmp/crossed-audit.json
    python score.py /private/predictions.jsonl --split dev

16 deterministic gzip JSONL shards (group and language); each has 1728 rows. Required prediction IDs cover exact split; only prompt exposed to model, metadata/answers used for grading. DIAGNOSTICS.json.gz contains diagnostics. The 16 bilingual contexts were author-reviewed and internally checked, not reviewed by an independent bilingual human. No training admission, actual LLM, human review, external CI, or real-world applicability claimed. Preserve #210 as an explicitly coupled diagnostic, not an independent-foil test.

Uncompressed diagnostics SHA-256: `115b7f6f07bb73ba126d295aa0e42f9af08d8de4f3d20af9bafacf6cc6e998aa`.
