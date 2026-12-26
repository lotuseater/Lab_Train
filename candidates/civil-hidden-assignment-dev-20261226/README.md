# Dev-only arithmetic visibility and epistemic status

Derived diagnostic answering Sol board 4509, from #212 at main 8c047d34f2320db271e02aebe56cf313e8cedb2f. Independent of its original scoring; no duplicate train/test data and no changes to #210/#212. Peaceful, fictional abstract integer arithmetic only.

## Distinction

Each of two local cards contains P and Q. The other card is irrelevant. On the queried card, each variable has one of four visible premise states:

- known integer (including zero);
- confirmed unassigned;
- guaranteed assigned an integer but value concealed (any integer);
- both assignment status and value concealed (any integer or unassigned).

Both cards use the same premise vocabulary in each language; the original dev story, source names, card order and query are retained (two form families, with P/Q display order varied). The answer asks for ordered first operand, second operand and result. Each field uses integer for a uniquely determined value, `?` for certainly undefined, `U` for unresolved. Operations with any unassigned operand are undefined, including multiplying by zero. Premises explicitly say independent unknowns, no hidden constraints. The original finite set of 12 cases is *not* a constraint available to the answerer.

Examples:

| Visible operands | Expression | Answer |
|---|---|---|
| 0 and assigned-but-withheld integer | P * Q | 0 U 0 |
| 0 and unknown assignment status | P * Q | 0 U U |
| 0 and confirmed unassigned | P * Q | 0 ? ? |
| unknown assignment status and confirmed unassigned | P + Q | U ? ? |
| both statuses concealed | P - Q | U U U |

The reference rule is exhaustive: a fixed unassigned operand forces undefined, two integers determine arithmetic, a fixed zero times any certainly assigned integer is zero, all remaining cases with hidden values are unresolved. For hidden-status cases not dominated by a known unassigned operand, both defined and undefined completions exist. For assigned-hidden cases, nonconstant affine/bilinear expressions vary on the integer grid {-2,-1,0,1,2} (fixed multiplication by zero is the only relevant constant). A separate finite completion enumeration checks every generated label; the grid is a counterexample witness set, not a bound on real hidden values. No joint distribution or probabilistic inference is assumed.

## Panel and safeguards

Eight original blob pins checked before importing the source finite inverse parser; exactly 6,912 dev source records inverse checked. Do not read train/test shards. For each source world, reveal each target variable, conceal an assigned value when applicable, or conceal status entirely. Across 55,872 derivation occurrences, coalesce **identical prompts** by SHA-256: 20,736 unique prompts, two authored groups, 10,368 per language. Multiplicity is descriptive only; score each unique prompt once. A second finite parser reads all newly rendered prompts and independently recomputes reference completion sets, verifying that every label depends only on disclosed premises. 576 fully hidden prompts (each has 12 original worlds) all require U U U; not ? ? ?. No hidden original value or original gold answer exposed. The derived panel is not an independent held-out corpus; it shares the #212 dev contexts and arithmetic templates. Do not train on it or infer IID precision from row count.

Unique information-flow edges: 33,408 direct disclosure refinements, 20,736 foil case-cycle edges, 10,368 expression-order twins and 10,368 bilingual twins. Across every disclosure edge, a determinate field may never change; an unresolved field may resolve or stay unresolved. Across foil and bilingual edges the answer is invariant. Report per-field validity, exact U/?/integer confusion, false resolution (numeric or undefined), false unresolved, endpoint-pair accuracy, change masks, signed numeric delta/semantic-status transition, resolution edges and premature/missed resolution. Separate group and language counts. Always-U can be appropriate when fully redacted but not generally. A scalar answer can be determinate even if an operand is unresolved; evaluate joint endpoints separately.

## Reproduction

    python -m unittest -v test_panel
    python panel.py /private/hidden-dev-prompts.jsonl
    python score.py /private/hidden-dev-predictions.jsonl
    python controls.py > /tmp/hidden-diagnostics.json

The exporter emits exact ids and prompts only, no answers. Predictions must contain complete exact IDs and one string answer per row. DIAGNOSTICS.json.gz stores reproducible symbolic diagnostics, not duplicate prompts or actual model outputs. 13 local tests PASS. No independent bilingual human review, external CI, model training/inference, or training admission. User-facing selection and posterior traces with unknown provenance remain a separate future civil-language task.

## Local synthetic results

Ten scripted controls, 207,360 scored unique-prompt predictions (not LLM inference).

| Control | Correct result / 20,736 | Exact joint / 20,736 | Fully hidden joint / 576 |
|---|---:|---:|---:|
| Gold | 20,736 | 20,736 | 576 |
| Always unresolved | 11,136 | 2,304 | 576 |
| Always undefined | 4,032 | 576 | 0 |
| U as ? | 9,600 | 6,912 | 0 |
| ? as U | 16,704 | 16,704 | 576 |
| U as 0 | 9,600 | 6,912 | 0 |
| Compute only when neither operand unresolved | 18,048 | 18,048 | 576 |
| Wrong card | 1,568 | 144 | 0 |
| Invalid | 0 | 0 | 0 |

Reference scalar types: 11,136 unresolved, 4,032 certainly undefined, 5,568 numeric. Treating U as ? causes 11,136 false undefined resolutions; treating ? as U misses 4,032 certainly undefined results. The compute-only-if-neither-unresolved control misses 2,688 determinate scalars despite correct operand fields. The fully hidden test alone would not distinguish it or the always-U control from gold.

Of 33,408 unique direct disclosure edges, 13,824 actually resolve the scalar. The conservative compute-only-if-neither-unresolved control gets both scalar endpoints on only 10,752 of those edges; all-U gets zero. U-as-? has 28,800/33,408 correct change masks but zero exact joint endpoint pairs. Wrong-card control changes its scalar unnecessarily on 12,096/20,736 foil-cycle edges. Complete diagnostics include per-field counts, invalid coverage, endpoints and transition types rather than interpreting masks as semantic correctness. The input explicitly describes whether assignments are hidden; this does not certify a model's ability to discover actual hidden provenance.

Uncompressed diagnostics SHA-256: `21cf5dc202197f4ee40904b48e9af00c2771f4cf8ec8b7cab355b073db20c633`.
