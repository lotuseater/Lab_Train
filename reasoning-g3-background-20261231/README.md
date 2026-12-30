# G3 background implication training supplement

The actual G3 readout and parser audit (BOARD 12610–12613 and main-repo #6225) motivate direct supervision on the conditional clauses throughout each prompt. This train-only supplement contains 256 new abstract register worlds and 3,072 examples. Each prompt interleaves six signed implications with two facts about separate entities. Three of the six implication forms put the consequence before the condition. The formal annotations always record antecedent first and contain every clause and the query in text order.

Every world has a matched polarity mirror and three queries in both languages. Each prompt has three positive and three negative rules, and each of the six forms occurs 768 times per sign and language. There are 512 each of true, false and unknown per language. The positive and negative answers cross signs within the same worlds. For an unknown query, its antecedent has no fact for that entity. The two facts bind independent records, and implication clauses without activated antecedents still receive full supervision. Worlds use new generated names and traits and original bilingual phrasing. The dataset targets ordered-role, sign and fact parsing across controlled wording. The implication graph uses disjoint unary rules, so it does not measure deeper reasoning or natural-language transfer.

## Native qualification input

Use `data/train.jsonl.gz` as a separately pinned candidate. Keep the existing banks available as the baseline. For a prospective matched qualification, hold the total answer-token budget constant by substituting matched answer-token mass, sample complete 12-row groups, and log answer-token counts by language and label. Use `statements`, `statement_ends`, `question`, `question_end` and `formal` for full-clause Native supervision. Only `prompt` is model input. Test all-clause exact parse, background ordered roles and sign, and fact retention under the already registered readout. No run is part of this dataset change.

The Qwen 3.5 9B Native B2 layout check consumed 512 final-answer tokens for each language × label stratum, with zero skips. Bilingual counterparts have byte-identical formal targets, giving equal formal target token counts when using the same tokenizer and target serialization. Prompt token counts differ across languages. The Native formal-engine and grounding harness agreed on all 3,072 answers. The independent verifier parses the bilingual prose from UTF-8 offsets and checks entailment by testing both signs of the query against a Horn CNF.

The overlap audit pins the three readable G3 training banks and #415/#416 (89,598 training file rows plus 4,608 held file rows), with zero exact normalized matches for world keys, formal problems, prompts, premises or individual premise clauses. #417 remained sealed. Evaluation can compare the frozen data from its side against the pinned train file before a qualification run.

```sh
out=$(mktemp -d)
python -B build.py --out "$out"
diff -qr data "$out"
python -B verify.py | cmp - AUDIT.json
python -B overlap.py | cmp - OVERLAP.json
```

The train data is original synthetic material under CC0-1.0. The manifest pins its SHA-256 and row count.
