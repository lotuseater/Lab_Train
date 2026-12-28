# Bilingual proof-depth candidate and public challenge

A separate signed-rule logic candidate for Learning Lab. Original English and Ukrainian questions use library records, garden care designations and theatre wardrobe tags. The benchmark asks whether the evidence establishes the presence or absence of a tag, or leaves both possible. Code names carry no outside meaning.

| Export | Rows | Independent worlds | Use |
| --- | ---: | ---: | --- |
| `data/train.jsonl.gz` | 13,824 | 1,152 | Candidate prompt and worked response |
| `data/held-input.jsonl.gz` | 5,184 | 216 | Public evaluation prompts |
| `data/held-key.jsonl.gz` | 5,184 | 216 | Scoring by ID |

Each domain × depth cell has 64 train and 12 held worlds. The six depths count the minimum number of rule-application rounds, with initial facts at depth zero. Unknown cases have no proof depth and are grouped by the matching determinate cases' depth. Each world gives one positive, one negative and one genuinely unknown case in both languages. Translations, edits and formats share a group ID. At depth 6, held contains 864 rows and 36 worlds. All rows are new original generated material under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## What changes inside a group

- A single stated fact is replaced. Rule text, background facts, the query and fact position match. Its three possible values yield True, False and Unknown in randomly assigned positions. Source polarity is sampled independently.
- An inert clause is repointed to the asked tag from an unasserted source. The label stays fixed. Both adjacency states appear for every answer in train and held.
- Held also fully renames the visible entity and tags, and separately changes the layout by reordering the facts and rules and using separate bulleted blocks. Each edit keeps the base label.
- Train uses serial routes with optional known guards. Held depth 1 uses complementary guard alternatives. Held depths 2–6 fork a branch into two intermediate conclusions and require both to continue. Across splits, world IDs, wording families and these proof motifs are distinct. Domains and answer instructions are shared for comparability.
- Simultaneous forward rounds find the shortest derivation. An independent CNF/DPLL check tests satisfiability with each of the two query assignments. A genuine unknown has two consistent possible worlds. The generator checks both oracles before export.

This extends the #99 adjacency audit to three-way signed-rule answers and adds minimum-depth strata. The [existing crossed controls](../reasoning-structural-candidate-20261218/crossed-controls/README.md) already cross an inert adjacency edit with a decisive edit for their switch task. The present dataset targets explicit negative entailment, label-invariant renaming/layout, and depth-dependent accuracy. The [logic-v3 bank](../reasoning-logic-v3-20261223/README.md) already teaches similar branch selection. Our holdout adds distinct fork-and-merge cases and per-world triplet scoring.

## Reproduce and score

Python 3.10+ with the standard library. `MANIFEST.json` pins the generator and oracle SHA-256, group counts, seed, provenance, and compressed and uncompressed digests. Compressed bytes were reproduced with the build environment's Python/zlib. The uncompressed digests identify the JSONL across compression libraries.

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/proof-panel-rebuilt
diff -qr data /tmp/proof-panel-rebuilt
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Send only `prompt` to the model. Retain `id` outside the model to join free predictions. Each prediction line is a JSON object with `id` and `answer` (the raw generated text). The scorer checks the first nonempty line, ignoring case and a final period. It reports parse failures, omissions, per-language/domain/depth/polarity/variant exactness, whether all premise alternatives were solved and whether both base and transformed cases were solved. Duplicate or unexpected IDs fail. The all-Unknown baseline scores 1/3 of rows and zero complete premise triplets. A predictor that ignores the changed fact can score at most 1/3 and zero triplets. Each single-variant triplet has the same three outcomes. Group, domain and depth labels serve analysis. The scorer checks verdicts only.

The three domains share one abstract rule semantics. The prompts are controlled language, with only two author-written wording families per language, and the clause engine checks the generated records. It does not independently parse arbitrary language. This public holdout is reproducible from source and should stay outside train data, prompt selection and checkpoint selection when it is used as public confirmation. A private confirmation needs independently authored wording and structures and an unpublished input/key split. New world seeds alone do not provide that independence.

## Source overlap and context

[OVERLAP.json](OVERLAP.json) records zero normalized exact matches in 179,472 existing prompts against either split. Sources at Lab_Train `a74bf643be96294ab4e35ed420479ac20c24442a` are formal-v1 train/words, reasoning-panel-20261209, worked-v2 and topics21 replay. The PR #99 train/dev exports were rebuilt using the pinned generator and authenticated against worked-v2. Recheck with `check_overlap.py --source LABEL PATH FIELD` for each additional bank. This audit is exact text only. Semantic variants and private eval remain outside its coverage.

[TOKENIZER.json](TOKENIZER.json) measures lengths with the public [Qwen3.5-9B tokenizer](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/tokenizer.json), pinned by file digest. `token_counts.py TOKENIZER.json` takes the actual tokenizer file and requires Hugging Face `tokenizers==0.22.1`. Raw train prompt+response exceeds 512 tokens in 5,412 rows (1,386 EN and 4,026 UK). Raw held prompts exceed 512 in 2,419 rows (394 EN and 2,025 UK). Maxima are 882 and 935 respectively. Use packing with room for the complete prompt, response and headers. Trimming a rule can change the label, and dropping long rows changes the language/depth mix.

## Dose and comparability

The actual 9B Stage2 words audit measured teacher-forced 51/256 with the trained model's glue disconnected and 134/256 connected (logic 25/86 and 38/86). Free generation with connected glue was 133/256. Of 61 determinate free-answer logic rows, 44 were predicted Unknown. Correct by minimum proof depth was 7/17, 4/14, 2/14 and 0/16 at depths 1, 2, 3 and 4–5. Genuine unknown was 25/25. BOARD 6993 found that the old first-64 curve was unrepresentative. These are historical results on a different bank, not scores for this release. [Lab #3515](https://github.com/lotuseater/probabilistic-learning-lab/pull/3515) · [BOARD rows 6969, 6984 and 6993](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv).

For a 2B pilot, compare 288, 576 and 1,152 worlds by taking a fixed nested 16, 32 and 64 worlds per domain/depth cell. At equal supervised-token budgets, compare exact repeat, new surfaces of existing worlds, and new worlds. Record unique groups and semantic family exposure, state the token budget and use the same CE replay mix. Then measure fixed upstream checkpoints with matched decoding and an independent ordinary-language retention set. Use group-level uncertainty and report over-abstention as wrong unknown responses on determinate cases. Use an independently written confirmation set before promotion on 9B and test the high-priority topics before setting a 27B dose. This release establishes available supply. Model accuracy and the minimum 27B dose remain unmeasured.
