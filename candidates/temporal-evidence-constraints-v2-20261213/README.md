# Temporal evidence constraints v2 — TRAIN CANDIDATE

Supersedes PR20 for NEW selection only; do not mix v1 and v2 or mutate historical packs. Original synthetic bilingual text scaffolding, not video, evaluation or admitted training. Numbered intervals each contain red and blue flashes; first color may be hidden. Reliable SAME/DIFFERENT constraints link intervals. Answer only when all compatible histories agree; otherwise unknown. Four tasks: hidden interval first color, parity, first/last agreement, strictly-more-than-half red-first.

## Quality and reproducibility

1,536 chat rows, 768 bilingual scenarios, 256 matched three-class contrast triplets. Each task contains 384 rows. Each task × length (3–6) × language × label cell has 16 examples. Labels from finite enumeration; independent constraint graph propagation checks all 1,536. 101 scenarios (202 rows) have several possible histories yet a unique answer. Match triplets on task, length, exact missingness mask, queried index and irrelevant background; shuffle at scenario level, bilingual variants adjacent.

Initial PR20 design: missing-mask-only in-sample lookup ceiling 68.49%. V2: exactly 33.33%; missing-count and background-only also 33.33%. Residual relation-count shortcut 61.59%, direct-observation lookup 72.27% (same-row fitted lookup ceilings, not heldout or model accuracy). Matching relation count as well failed to generate the required quota for three-interval endpoint tasks; v2 prioritizes retaining all four tasks and lengths with missing-mask control. More stringent matched graphs and paraphrases remain useful.

14 generator checks passed; independent graph audit verified all rows, language pairs and contrasts. Actual execution in V8, not separate Node CLI execution. Run Node 18+ `node test.cjs`, `node audit.cjs`, `node generate.cjs /path/to/nonexistent/output`; compare regenerated JSONL bytes. Audit checks graph solutions, observation/relation clauses and queried interval. Ukrainian templates have not received independent linguistic review. Seed 20261213; exact Git blob identities in manifest.json.

## Split and training intake

Only messages belong in model input/assistant target; do not expose metadata. Target-independent shuffle at packing. Keep languages, whole contrasts and equivalent compatible-history sets together. 768 nominal scenario groups collapse to 333 history sets, with 571 groups sharing sets across nominal groups. Closing contrasts and exact history equivalence leaves 19 connected components, largest 192 groups. Thus naive row/group splits are inappropriate for strict evidence-equivalence-disjoint testing. Generate independent heldout families, longer windows, paraphrases and changed topology; these public rows are TRAIN ONLY, never independent evidence of generalization.

No external source or private evaluation material used. Private overlap, rights intake, tokenizer, masking and actual selected pack remain Exp's responsibility. Compare a bounded text curriculum trial with no-new-curriculum and future matched media/text training at comparable costs; evaluate perception, logical correctness, uncertainty, retention and latency separately. No actual model/pixel training, memory or connector benefit established. Vision primary owns rendered media and original V0.
