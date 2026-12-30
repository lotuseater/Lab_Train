# Bilingual causal count prefixes

Count slice of BOARD 10860 with the causal separation requested in 10865. This pack is an opt-in supervision source for working-memory and numerical-state checks. It has no catalog or CE registration.

Each world has two labeled stocks and a chronological story of gains, losses and transfers, including a sentence that changes no stock. A twin changes only the quantity of one middle transfer. Both stocks then differ by one unit, in opposite directions, at every later prefix. In each language, two questions read different stocks from exactly the same story. The gold gives both live quantities at every sentence boundary.

| Split | Independent worlds | Story variants across both languages | Queries |
| --- | ---: | ---: | ---: |
| Train | 384 | 1,536 | 3,072 |
| Held | 128 | 512 | 1,024 |

Both splits cross short (5–12 sentences) and long (17–32 sentences) with small (12–23) and large (34–54) initial stocks. Final stocks can fall outside those initial ranges. Train and held use disjoint worlds, label sets, and narrative families. Their source settings differ as well: the held families are the game cupboard and swap table.

## Consumption

- `*-writer-input.jsonl.gz` gives one context for both queries, with exclusive UTF-8 byte offsets in `sentence_ends`. Slice the context through the relevant offset for prefix-only evaluation. Feed the context (or causal prefix) to the writer. IDs, world IDs and language tags are join metadata.
- `*-queries.jsonl.gz` holds the two separate question texts for a read-only consumer of the written state. Reuse the same state for both queries. Keep the query text and ID out of the writer call.
- `*-key.jsonl.gz` holds ordered entity labels, parsed events, state as integer pairs, `running` as one short string per sentence in the same entity order, and both answer IDs and values. Use it for training supervision or evaluation. The edited sentence index is one-based and exists only in the key.
- Score exact both-stock state by sentence, strict paired question correctness by world, edit response before and after the intervention, and no-op retention separately. Report English and Ukrainian separately. The pack tests causal inputs and gold. Writer-state equality under query swaps requires a model run.

The offsets are byte offsets in the provided text. A consumer must map them with its own tokenizer. The current `experiment_rim_host` pretokenized loader expects `ids`, `n_prompt`, and worked-step targets; these files are a text-level source and need an adapter for that loader. Native model training was not run.

## Rebuild and audit

Original synthetic civilian stories, CC0-1.0. Rebuild with `python build.py` in this directory. Run `python verify.py --reference-root /path/to/Lab_Train` from this directory against Lab_Train at `fbe016dfebc62769468bffad5a967c1e4658f597` (W72, #357, #370 and #371). The independent verifier parses both languages, uses signed prefix sums, checks every boundary, validates single-sentence twins, tests invariant no-op state, and compares canonical ledger shapes with earlier packs after dropping no-ops and renaming labels. It also checks compressed file pins and a byte-identical rebuild.
