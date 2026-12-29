# Crossed absence and denial bank (BOARD 10903)

This is a new opt-in, general abstract propositional-logic bank, distinct from w72-tollens and the negated question text bank. It supplies the specific third-arm dataset request from Literature, Reasoning and Review. No existing bank is modified.

Three missing-evidence modes are crossed with three proof endings: explicit denied trait (r_not), exclusion rule (r_ifnot), conjunction (r_and). Additional mixed proofs require both a conjunction and an exclusion. A complete proof entails that the queried antecedent is false. Each world has four members, EN/UK paired:

- complete: false;
- missing: a necessary rule or fact is replaced by an irrelevant same-slot record, or a link is broken by swapping consequents with a distractor rule; unknown;
- irrelevant: a non-proof fact changes; false;
- affirmed: reverse the terminal evidence sign; unknown.

Record counts and query are identical within each quartet; link variants additionally preserve whole premise lexical token multisets (not claimed tokenizer lengths). Depth of the initial chain is 1–3. Formal record strings, localized statement fields, literal field occurrences, byte offsets and response are included in the existing formal-bank style. The train set omits the pure r_and / missing-fact cell in its entirety (mixed conjunction+exclusion is a separate explicitly named family). All 12 held cells use fresh disjoint world names and trait vocabularies, and held is public development, not sealed.

| Split | Prompts | Independent world quartets (bilingual) | Proof/absence cells |
|--|--:|--:|--:|
| train | 3648 | 456 | 11 |
| held | 1536 | 192 | 12 |

Independent exhaustive Boolean-model verifier checks satisfiability for each entity and both truth assignments of the query: 5,184/5,184 label agreements. 464 paired link controls preserve lexical multisets, all UTF-8 layout/field checks pass, no duplicate prompts. Model inputs must exclude labels, formal solution, variant/family, metadata and keys unless explicitly running a formal specialist. Report quartet-complete metrics and cellwise coverage, not row averages only. This is a candidate, not a registered Native bank: actual C++ engine, tokenizer and pointer-mapping must be checked before training. No model or GPU run.

```sh
node generate.mjs /tmp/absence-rebuilt
node verify.mjs /tmp/absence-rebuilt
node verify.mjs
```
