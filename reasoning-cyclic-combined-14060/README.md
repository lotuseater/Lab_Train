# Bilingual cyclic implication candidate for B2 and C

BOARD 14060 and 14065. This optional candidate teaches consequences of closed and broken implication chains in ordinary English and Ukrainian. It contains 192 independent training source worlds from #481 and 4,608 bilingual rows. Each world contributes nine existing formal tasks and three fresh question switches, rendered in both languages. This is 1,728 exact formal reuses and 576 additional queries on the same worlds. Use the existing #481 specialist weights and treat these as language-side examples. The candidate does not add 4,608 independent specialist tasks.

All languages and each cycle length 2–5 have equal true, false and unknown support. Seeded closed/broken pairs change one implication consequent and flip the answer. Stable-side-branch pairs preserve the answer. Each world includes an off-person control. A four-question subgroup holds every premise byte fixed while the answer changes with the queried trait. Two of those queries are entailed and one each is refuted or unknown. A rule-blind system cannot pass the seeded pairs and a query-blind system cannot pass the four-question subgroup. The prose was rendered from 16 authored training families with ordinary contexts and arbitrary marks. This checks targeted shortcuts and does not establish freedom from every shortcut.

## Artifacts and evaluation boundaries

- `data/train.jsonl.gz` is the only new train member. It has the Native B2/C fields and byte offsets. Keep all 24 rows of a world together during sampling.
- `data/replay-pairs.json` maps each cyclic block to 24 pinned ordinary-prose draws from the existing #532 train member. Resolve `ordinary_ids` against the pinned member, not an evaluation file.
- `eval-inputs/combined.jsonl.gz` supplies 1,536 English/Ukrainian prompts from 64 fresh worlds. Each row has only an opaque ID and prompt. Score free answers by language, cycle length, inference direction and full matched world.
- `eval-inputs/specialist.jsonl.gz` contains 1,024 formal tasks from 64 other fresh worlds. Each row has only an opaque ID and an unsolved formal problem. Score seeded flips, off-person and detached controls, stable branches and complete worlds at the same saved weights and rounds.

The two held panels are disjoint by directed graph signature from each other, the reused #481 training worlds and the earlier #481/#484 panels. Existing evaluation files were preserved. `GRAPH-AUDIT.json` and `QUALIFICATION.json` give the additional scoped checks against #532 and the #432/#474 train references, and exact prompt, ID, world and named-formal checks against registered historical panels. Small logical motifs and vocabulary may recur. Final labels, grouping metadata and private held builder are outside this repository. The public eval inputs are never training material.

## Matched replay recipe for a future approved comparison

Keep an identical ordered base stream across both arms. In the cyclic arm use the 24 cyclic IDs for each world block. In the control arm use the corresponding 24 #532 replay IDs, drawn as eight complete ordinary-prose worlds, four per language. There are equal row and base answer-token counts in every block, with exact language and answer-label counts. The same format should apply EOS and answer weighting on both sides. The control reuses 221 existing #532 worlds. Record this reuse as replay dose. Across the 192 blocks the cyclic arm has 1,387,780 prompt tokens and the replay control has 1,389,157, a difference of 0.10%. The largest absolute per-language block difference is 346 prompt tokens. Measure actual packed dose and padding rather than treating all individual blocks as token-identical.

For illustration, at 1,500 updates × 32 rows, insert one whole matched block at update index `floor(k*1500/192)` for each zero-based block index `k`. This places all 192 worlds once, 4,608 of 48,000 draw slots (9.6%), with 43,392 shared base slots. Shuffle the block order using the same seed for both arms. This is an opt-in comparison plan, not an admitted Native schedule or a request to start a run. Confirm registration, grouping and packed context with GlueBridge and C before admission.

## CPU checks

The independent exhaustive truth-table verifier and the pinned Native #6548 reader and exact solver agree for 4,608 train and 1,536 Combined held rows in each deployed slot. The exact Native typed compiler and interpreter accepted the separate 1,024 specialist rows. The two fe000e3e tokenizers emitted identical IDs and round-tripped all cyclic, Combined and replay prompts without collisions. Train prompts span 152–515 tokens and Combined held prompts span 193–574. A 512 cap clips six train and 87 Combined held prompts, all Ukrainian. Keep the full context.

The train builder requires the checked-in #481 source path and its pinned Git objects. It emits only train material. Qualifying the private held keys is an Evaluation operation.

```sh
dir=reasoning-cyclic-combined-14060
out=$(mktemp -d)
python -B "$dir/build_train.py" --repo . --out "$out/rebuild"
cmp "$dir/data/train.jsonl.gz" "$out/rebuild/train.jsonl.gz"
cmp "$dir/data/TRAIN.json" "$out/rebuild/TRAIN.json"
```
