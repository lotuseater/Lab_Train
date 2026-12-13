# 27B multitopic pack, 10 December 2026

**Current Values draw and held-out separation.** The verified draw contains sixteen bilingual political-ethics questions from eight cases. The legacy-source audit recovered 1,630 screened distinct candidates and the training coverage gate remains held. [Current pack report](training-pack/REPORT.md)

**Latest hand-back.** The sealed 102,021-question corpus has been materialized and remains below the coverage and answer-validation gates. [Training-pack report](training-pack/REPORT.md)

**52,256 distinct questions from 232,623 packed records. The pack is 47,744 short of the 100,000-question floor.**

| Topic | Distinct retained |
|---|---:|
| Ukrainian | 41,359 |
| Values | 228 |
| Politics | 0 |
| C++ / software engineering | 6,893 |
| Logic / probability / reasoning | 3,776 |
| **Total** | **52,256** |

**Evaluation separation.** Zero direct matches remained against the frozen 56-item panel. Across the full check, 3,477 source rows were quarantined as possible translated or paraphrased equivalents. The guard checks English and Ukrainian concept combinations in prompts and answers, and quarantines source values-area tags shared with the panel. It activated on all 56 frozen forms and matched 13/13 deliberately reworded controls after tuning, while retaining 4/4 unrelated controls. The controls do not estimate recall. Implicit analogies, unlisted wording and other languages can evade the guard. Topic matches can also exclude independent questions, which contributed to the zero politics count. [Cross-language contamination study](https://aclanthology.org/2024.emnlp-main.990/)

**Size and quality.** The retained corpus contains 12,588,128 content tokens with the pinned reference tokenizer. The paired evaluation contains 809 English and 1,239 Ukrainian prompt tokens under the same tokenizer. Answer correctness and training quality remain unmeasured. Each of the 2,613 explicit math or programming fact/problem keys has one retained row. This corpus is therefore thin for acquiring new facts through diverse exposures. [Synthetic continued pretraining](https://arxiv.org/abs/2409.07431)

**Named next action.** The acquisition audit verified **274,300** distinct questions across the sealed corpus and underused sources. A capped, independently counted **102,021-question** candidate keeps the 52,256 sealed questions, adds 42,000 from one reason-mix bank, 4,368 spatial questions and 3,397 filtered C++ questions. Politics remains at zero and answer curation is open. [Source counts and curation action](ACQUISITION.md)

**Training dose once the corpus qualifies.** Run at least **3,600 optimizer updates** and enough updates for one measured coverage pass. Continue while the fixed, topic-macro new-question score rises. Use three consecutive checkpoints without a material gain to call a plateau, with per-topic retention checked at each checkpoint.

The sealed GEC pack contributed 9,123 distinct questions. Its raw JSONL failed the source hash check. The recovered pack used the original tokenizer and checksummed arrays, and a 32-record independent re-render reproduced all original token IDs and target masks. The manifest names the verified MinIO corpus and all input hashes. [Manifest](assembly/manifest.json) · [Checksums](assembly/SHA256SUMS) · [CPU receipt](REVIEWED.log)
