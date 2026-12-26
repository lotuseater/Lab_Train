# Notebook selection versus arithmetic: paired dev diagnostics

Civil mathematical notebook examples only. Follow-up to #204 and board 4330. This is an add-only *derived diagnostic*, not new independent training data, a held-out evaluation, a causal mediation estimate, or a replacement for the frozen scorer. The eight source blobs in SOURCES.tsv are pinned and checked before use. No train/test prompts are read or emitted.

## Three views

- `trace`: 1,536 world/language pairs from 3,072 original select/compute dev records. Context is byte-identical across views with the same world. The new query asks for P, Q and the result in a single response. Correct selection and correct result are scored separately and jointly; arithmetic conditional on a correct same-response selection is not the same as arithmetic given a correct selection in a separate prompt.
- `supplied`: 234 unique language/expression/operand prompts. This explicitly supplies the correct selected values and removes the selection context. Keep both unique accuracy and world-weighted accuracy (1,536 occurrences) because repeated arithmetic problems are not independent. Multiplicity histogram: 182 at 2, 4 at 4, 46 at 24, 2 at 26.
- `missing_scope`: 768 distinct prompts, one per pair of otherwise identical contexts with two possible notebook scopes. Verify that the scopes select different value tuples; neither notebook is specified in the query. Explicit bilingual clarification is distinct from a known scope with a withdrawn/undefined value. The answer convention is explicitly taught in the query, so success does not establish spontaneous clarification.

Six original dev story groups and two original dev form families; context, axes and labels retain the source's template dependence. Build in memory, export only id/prompt as needed to a private path (no stored duplicate dataset in this change). The original inverse parser verifies labels and scope; the supplied-values parser checks its operands independently. Output grammar: trace exactly three integers or '?' separated by whitespace; supplied exactly one integer or '?'; missing scope only localized clarify/уточніть. Invalid and clarification responses do not earn arithmetic credit.

```sh
python panel.py trace /private/trace.jsonl
python panel.py supplied /private/supplied.jsonl
python panel.py missing_scope /private/missing_scope.jsonl
# Inference separately, predictions JSONL {id, answer} with all exact IDs.
python score_views.py --trace /private/trace-pred.jsonl --supplied /private/supplied-pred.jsonl --missing-scope /private/scope-pred.jsonl
# Optional --original /private/original-pred.jsonl (complete original dev predictions).
python -m unittest -v test_views
python controls.py > DIAGNOSTICS.json
```

Report exact coverage, own-stated-selection consistency even for wrong selection, result accuracy, joint accuracy, correct-result given wrong selection, defined/undefined and clarification errors, paired counterfactuals, bilingual agreement and both-correct, per-group and per-form metrics. Group macro and leave-one-group-out ranges are descriptive, not independent-sample confidence intervals. Supplied/trace differences cannot isolate a causal mechanism (prompt format and context change). Original separate-answer score stays separately frozen.

## Actual local synthetic controls

10 scripted controls, 25,380 derived predictions and 3,072 gold original predictions reused per control; all are symbolic, not model outputs or human evaluations.

| Control | Correct selection / 1536 | Correct result / 1536 | Joint / 1536 | Supplied / 234 |
|---|---:|---:|---:|---:|
| Gold | 1536 | 1536 | 1536 | 234 |
| Stale selection | 1152 | 1152 | 1152 | 234 |
| Treat draft as current | 768 | 768 | 768 | 234 |
| Treat copy as latest | 1344 | 1344 | 1344 | 234 |
| Always add | 1536 | 640 | 640 | 138 |
| Reversed operands, correct result | 0 | 1536 | 0 | 234 |
| Always undefined | 0 | 192 | 0 | 92 |

Stale: correctly selected traces compute 1152/1152, wrong selections are internally consistent 384/384 but compute the gold result 0/384. The separate original gold controls still score perfectly. Copy-as-latest withdrawal recall 96/192. Reverse-selected gold-result consistency with own wrong selection 1088/1536 (commutative/undefined cases). Always-add supplied world-weighted 640/1536 vs unique 138/234. Always-undefined false abstention 1344/1344 defined cases. Both guess-scope and all-undefined-for-missing-scope fail clarification 0/768 despite perfect full-scope trace answers. Gold passes 768/768. Nine local tests include ID/coverage, inversion, counterfactual and failure controls.

Before interpreting real model output: verify checkpoint ancestry, prompts, full exact IDs, stop/output completeness and native receipts separately; preserve old frozen scores and test split. Real predictions and reviewer judgments have not been collected for these new views.
