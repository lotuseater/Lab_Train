# Signed verdicts under independent renaming and rule order

A bilingual development-only follow-up to BOARD 7428. Use it alongside the existing tiny-host diagnostics to separate class choice from output spelling and to separate two rendering interventions. Keep the registered checkpoints, replay and confirmation panels pinned.

Each of 72 worlds crosses two bijective code assignments, two permutations of the rules and three observed ticket statuses, with the same graph and query in English and Ukrainian. This gives 1,728 prompts and 576 complete true/false/unknown triplets. Each decisive proof has depth 6, 7 or 8, with 24 worlds per depth. Unknown rows share the corresponding decisive depth stratum. Changing the observed ticket activates the positive route, negative route, or neither. Unfiled tickets are absent evidence. Dead-end rules feed neither exit.

Renaming and order are fully crossed. At fixed naming, ordering and truth edits preserve the word and punctuation multiset. That gives a 1/3 upper bound for a bag-only verdict predictor with fixed world, language and naming, and zero complete triplets. All 864 renaming pairs and all 864 order pairs match in raw Qwen prompt length. Maxima are 184 English and 266 Ukrainian tokens before the template and answer allowance. No exact or detected near collision was found against 200,290 named prior rows. [Audit](AUDIT.json) Forward closure and an independent CNF decision agree after reconstructing the visible rules and facts for every row.

Send only the prompt. The scorer reports normalized class choice, literal answer equality, both sides correct for each rendering intervention, changed output, complete label triplets and complete bilingual worlds. Report proof polarity and matched depth alongside the pooled metric. The panel diagnoses structured symbolic wording and order; it supplies no trained performance or forward-transfer evidence.

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/signed-rendering-dev
diff -qr data /tmp/signed-rendering-dev
python3 -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" | cmp - AUDIT.json
python3 -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows carry `id` and `answer`. Use the [#242 source and tokenizer recipe](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) for the overlap audit. Named lexical checks do not certify absence of arbitrary paraphrases. Keep the development rows and keys outside CE and final confirmation. Original data marked [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
