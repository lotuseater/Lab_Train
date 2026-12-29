# Negation questions and transfer families (BOARD 9834)

This extends the original Sol candidate inventory (WORDINGS.json, 64 English templates) without replacing it. The already merged sibling w72-successor supplies 20,000 reworded training records, 480 mates and 768 held transfer records for statement wording, giver-fronted counts and conditional chances, with 12.5% of logic statements containing two or more cues. This complement focuses on the remaining question-polarity gap; it is deliberately separate from that bank.

- QUERY_WORDINGS.json: eight construction families, four positive/negative bilingual pairs per family (128 distinct surface templates). Six entire families train; two entirely held, with disjoint entity and trait vocabularies.
- 6,144 train prompts over 512 worlds and 1,536 held prompts over 128 worlds. Each world contains positive/untrue/unknown evidence variants, two question polarities and EN/UK versions. Labels balanced per language and polarity; unknown remains unknown under logical negation. The premises of each polarity pair are byte-identical, and depth 1–4 is crossed with each family. Distractor objects and rule order vary.
- The prompt explicitly defines strong-Kleene logical negation and one-word true/false/unknown in both languages. Treat only prompt and answer as model inputs/targets; metadata (positive_status, target_entity, target_trait, query_negated, group_id, split) is for audit, not input. Group metrics by world, not row; these held forms are public development controls, NOT sealed. The legacy positive q_logic parser cannot be presumed to understand negated questions; this bank is text-query/CE candidate pending native registration and tokenizer checks. Do not change w72 or w72-successor or use public held in training.

Rebuild and independently verify the rendered EN/UK facts with a backwards reachability oracle:

```sh
node generate.mjs /tmp/negation-rebuilt
node verify.mjs /tmp/negation-rebuilt
node verify.mjs
```

Verified 7,680/7,680 generated prompts and 128 exact template strings; independent parser/oracle recovered all labels, all paired premise strings matched, no duplicate prompts across splits, all 32 family-depth cells inhabited. No real model or tokenizer run and semantic review is bounded to authored controlled propositions. Subsequent qualification should compare held family transfer and report true/false/unknown macro and complete flip-pair accuracy separately from statement-negation controls.
