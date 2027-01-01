# Scaled bilingual prose training member

Separate follow-up to [#531](https://github.com/lotuseater/Lab_Train/pull/531). The member adds **768 train-only rows from 256 new synthetic formal worlds**. Each language has 128 worlds and 128 rows of each label: true, false and unknown. In each world a single observed fact changes between the three versions, preserving the complete remainder of the prompt and its question. The positive and negative proofs span depths 2–9, with 64 proved rows at each depth. For each language the four combinations of positive and negative branch conjunctions each occur in 32 worlds.

## What was written and what was generated

[The surface library](surfaces.txt) contains 32 authored domain/language families, 16 per language. Each family supplies seven renderings for observations, facts, denials, conditionals, conjunctions and questions. The generator also uses 44 shared paraphrase forms. The 256 worlds are programmatically constructed and rendered from these forms. Their signed branch-depth/conjunction profiles are distinct. The three rows within a world share one proof setting and are correlated. The released rows are generated natural-language variations.

The status labels use ordinary Latin-script codewords and distinct fictional names, including in Ukrainian, so the current Native reader can bind the annotated roles. Distinct disconnected branches, facts about another person, signed facts and dormant rules vary the irrelevant evidence. Negative conclusions are explicit in the rules, including indirect phrasings that describe refusal, exclusion or a recorded absence. An unknown answer leaves both possible answers consistent with the statements.

## Qualification and dose

The independent SAT check tests both truth values of the query against the full signed rules for the named individual. A separate synchronous calculation verifies proof depth. Native C++23 at the #6548 pin independently checks the formal answers and reads the candidate through the common B2/C loader. Exact IDs, complete prompts, worlds, named formal records and operand-normalized full prompts were screened against the #531 prefix and its 16 pinned held references. This tests whole-record overlap. Short rule phrases and abstract reasoning patterns can recur.

The deployed 2B/9B tokenizer is identical at fe000e3e. Each prompt round-trips byte-for-byte. All 768 token-ID sequences are distinct across prompts and identical between the two slots. [QUALIFICATION.json](QUALIFICATION.json) gives exact lengths, answer tokens and corpus/draw fractions. No specialized reader hints fire on these prose rows. Their supervision is through the full reader and answer targets. The member has 273,109 prompt tokens and 768 base answer tokens. Prompts span 176–616 tokens. All 53 prompts over 512 tokens are Ukrainian, so a fixed 512 cap changes the language and depth mix. Keep the complete prompt, and group all three rows from a world when qualifying alternative sampling or held comparisons.

The 48,000-draw figure is an expectation under independent uniform row sampling with replacement. At 1,500 updates × 32 rows, the expected exposure is 873 new prose draws, 522 distinct rows, 248 worlds and 80 complete triplets. The calculation counts attempted draws. Measure free prose and complete world triplets separately from the short #525 controlled rows.

## Use as an independent member

The checked-in [train member](data/train.jsonl.gz) contains only the 768 new rows. The optional private materialization verifies the complete immutable #531 train prefix byte-for-byte, then appends the single new gzip member. This yields 42,226 train rows and leaves #527, #531, all held files and active banks unchanged. Use the existing held references from #531 for readout. The candidate has its own digest and requires separate Native catalog admission and matched B2→C parent provenance.

From the Lab_Train root:

```sh
dir=reasoning-reader-prose-scale-13911
tmp=$(mktemp -d)
python -B "$dir/build.py" --repo . --out "$tmp/member" --private-bank "$tmp/bank"
diff -qr "$dir/data" "$tmp/member"
```

For the Native check, use the #527 native audit program on the joined stream and again on the new member with oracle enabled. The #531 tokenizer audit compares byte round-trips and token IDs against the actual pinned tokenizer files. The dose tool consumes those receipts.
