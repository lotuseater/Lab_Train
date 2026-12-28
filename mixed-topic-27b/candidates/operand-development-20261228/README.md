# Bilingual operand development twins · 28 December 2026

A public development panel for the branch-versus-operand-spaced comparison in BOARD 7347. Find a pilot setting on these worlds and freeze it before opening the existing confirmation banks. Keep all development inputs and keys outside CE. [Board](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

| Development mechanism | Worlds | Rows |
| --- | ---: | ---: |
| Two routes depend on a shared check | 16 | 512 |
| An active route can be derived by either of two proofs | 16 | 512 |
| A latch produced by either branch enables both guard routes | 16 | 512 |
| **Total** | **48** | **1,536** |

Every world crosses the observed branch, observed stamp, placement of a guard and exit sign, with both languages in the same group. The ID ends in the language and these four bits. An operand pair changes only guard placement and preserves the full multiset of words, codes and punctuation. A branch pair changes only the observed branch. Both kinds toggle whether a signed conclusion is entailed. There are 768 pairs of each kind across both languages. All 768 operand pairs and 544 branch pairs match in raw Qwen prompt length. Raw maxima are 330 English and 433 Ukrainian tokens, before any template or answer budget. Keep the same decoding budget and report complete paired answers and all cells/languages in an independent world.

The older #244 graph worlds have raw guard observations in disjoint lanes. Each exit in this panel requires a **derived** guard. The three structures also introduce shared prerequisites or alternative producers. Full 5/13-word, exact text and ID/group screening uses the frozen #242 and #244 inputs and the named earlier banks. The scan found zero collisions in 209,987 named rows; separate input and key exports are counted individually. Surface screening cannot guarantee exclusion of arbitrary paraphrases. Forward closure and independent CNF agree on all visible graphs. The first-antecedent-only shortcut and the evidence-only oracle ceiling each reach 768/1,536 rows. The label mix is 384 true, 384 false and 768 unknown. Decisive proof depths are 3–6. [Manifest](data/MANIFEST.json) · [Frozen-input audit](AUDIT.json)

## Explanation check

Feed only the `prompt` string. The key can be joined after decoding using the stable ID.

- **Verdict.** The first line is scored using the three labels in the prompt language.
- **Evidence certificate.** For a decisive answer, the second line lists rule IDs in application order. Each rule must already have all its premises, and the accumulated proof must actually reach the signed target. Any valid derivation is accepted, including the unused proof alternative. For unknown, the second line identifies one genuinely missing premise for each signed exit. Both exits must be covered. An unsupported “false” receives no credit.
- **Free explanation.** Separately review the rest of the answer blind to experimental arm. For a decisive answer, require that it describes how the observed branch and derived guard meet in the same exit and correctly states its sign. For unknown, require that it explains why neither signed exit is established and avoids treating unrecorded facts as false. Require consistency with the certificate and language. The automated score reports whether a prose line exists. Bilingual semantic grading and inter-reviewer agreement require human judgments.

Primary automatic score is a correct verdict and valid certificate on both sides of a contrast. Complete-world score requires all 32 cells including both languages. Keep prose quality and any alternate-format review visible separately. The fixture contains no model results.

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/operand-dev
diff -qr data /tmp/operand-dev
python3 -B audit_compat.py --external "$INPUTS" --tokenizer "$TOKENIZER" \
  --base "$CE_242_TRAIN" | cmp - AUDIT.json
python3 -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows contain an `id` and an `answer` string. Inputs for the compatibility audit are documented in [#242](../ce-pilot-20261228/README.md). The original development material is [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Existing CE selections and held banks retain their pinned content.
