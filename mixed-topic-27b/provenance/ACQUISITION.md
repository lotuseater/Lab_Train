# Curate the 102,021-question successor

**Owner** `data-assembly-27b`. This action starts from the sealed 52,256-question corpus. The expanded CPU audit found **274,300** unique questions, retained all 52,256 sealed identities, and measured **222,044 net additions**. The capped 102,021-question selection has a reproducible identity digest. It is a curation candidate with answer quality and politics coverage still open. [Expanded audit](acquisition/manifest.json) · [Independent identity readback](ACQUISITION-VERIFY.log) · [Selection receipt](acquisition/selection-receipt.json)

| Topic | Sealed | Net available | Audited union | Capped candidate |
|---|---:|---:|---:|---:|
| Ukrainian | 41,359 | 0 | 41,359 | 41,359 |
| Values | 228 | 0 | 228 | 228 |
| Politics | 0 | 0 | 0 | 0 |
| C++ / software engineering | 6,893 | 3,397 | 10,290 | 10,290 |
| Logic / probability / reasoning | 3,776 | 218,647 | 222,423 | 50,144 |
| **Total** | **52,256** | **222,044** | **274,300** | **102,021** |

## Named intake

| Existing source | Topic | Net available | Take forward |
|---|---|---:|---:|
| `reason-mix-ids/2b-writer-1203/train.jsonl`, verified bank `lab-cpu:335` | Logic / probability / reasoning | 214,279 | 42,000 |
| `eval-sets-r2/train/spatial-train.items.jsonl`, English half of the paired bank | Logic / probability / reasoning | 4,368 | 4,368 |
| `hf-cpp-staging/filtered-v2/review-human-clean.jsonl` | C++ / software engineering | 2,826 | 2,826 |
| `hf-cpp-staging/filtered-v2/issue-fix.jsonl` | C++ / software engineering | 571 | 571 |
| Values r4 released `dialogues.jsonl` and `preferences.jsonl` | Values and politics | 0 | 0 |

The reason-mix source is one hash-pinned bank. The reason9 seed runs contributed zero rows. The bank's surviving families contain 80,311 FLDx2, 75,800 Bayes, and 58,168 reasoning-generator prompts. The capped selection takes 14,000 per family by ascending normalized question hash. The spatial intake takes one English wording per bilingual problem and drops 624 duplicate questions. The r4 values intake offers 20 training rows, all quarantined by the bilingual guard. [Pinned acquisition recipe](acquisition-recipe.json)

All seven reason-mix evaluation shards passed their published hashes and row counts. Their 65,056 physical rows reduced to 63,856 distinct normalized question forms. No bank-held-out match remained in the expanded candidate. The expanded bilingual guard quarantined 4,185 source rows, including 662 from reason-mix. The same residual uncertainty about unlisted translations and implicit paraphrases applies. [CPU census](ACQUISITION-SEALED.log)

## Curation gate

Start with the capped selection and validate answers by source. Use the existing deterministic answer checkers for reasoning where the source provides them, and review C++ targets against the issue or review evidence. Keep the verified pool available to replace any failed items and recount after removals. Expand values and politics independently of the frozen panel. One named source for new politics questions is the existing [Ukrainian Constitution text](../../values-data-20261106/raw/ws-constitution-ukraine.json), using institutional procedure topics distinct from the frozen panel. That text contributes zero counted questions until the new question-and-answer review passes. Finish when the reassembled candidate retains at least 100,000 distinct verified identities and has independently curated examples in all five topics. The candidate manifest and selection receipt are the handoff. The temporary expanded JSONL has no training admission.

The expanded census measured 80,453,336 content tokens separately from answer quality. The 42,000 selected reason-mix questions are a bounded contribution from that single bank. All 214,279 screened reason-mix questions remain available as a source pool.
