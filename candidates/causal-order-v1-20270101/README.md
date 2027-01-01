# Causal strict-order worlds (1 January 2027)

Generated entirely by `tools/lab-nn/tests/scene_causal_order_bank.cpp` in probabilistic-learning-lab PR #6324, merge 13293450e706a77da05c3043bdfaa536a58f82ba. Synthetic, freely reusable. Train 64 worlds, 1,024 rows, 8–12 entities, seed 2027010101. Valid 32 held worlds, 512 rows, 13–16 entities, seed 2027010102. No prompt overlap. Four variants (root, essential deletion, reverse insertion after deletion, sham redundant deletion) × four fixed query roles per world. `video` identifies world; `causal_variant`, `causal_query`, `question_index` identify contrasts; `scene` contains diagnostic witnesses, not writer inputs. Only typed visible relations establish the target. Group by world for uncertainty. No claim of trained model quality.

SHA256:
- train.jsonl `9aa2bd6e78455e55890abb571769fb48a8a004f59a839cd14af5420021475c13`
- valid.jsonl `ff919497fda89364c30a96bb460fb78bfb251be41d9de6041a274ed8eef397ec`

C++23 / LibTorch 2.16 CPU UBSan: actual SceneRows, named parser and exact teacher validated all rows; premise and witness coordinate gradients passed finite/nonzero checks. Full details in PR #6324. Compare matched text-only, named imagination and ordinary named-imagination controls; hold valid entirely out of training.
