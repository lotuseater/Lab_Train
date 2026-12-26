# Civil dev audits: trace faithfulness and field-intervention spillover

Add-only auxiliary diagnostics after board 4368/4369, #207/#206. Only benign mathematical notebooks and fictional community-club repair/optional booked slots, not real people, guilt, worth, sanctions, operational decisions, force or targeting. No new independent story or training/test prompts. Prior frozen scorers and data unchanged. 11 direct source files pinned at fddc55ed98df0904f7320ff94496c6f79231177e; #207 verifies eight nested #204 source pins. Existing finite story/form inventories are used (including inventory metadata), only dev JSONL record files are opened and only dev prompts used. The source modules use conflicting local module names, so run each script in a **separate process**.

## Trace audit (#207)

Same 1536 dev world-language traces and 234 *unique* supplied-operand calculations (1536 world-weighted). Full coverage required. Strict pre-existing trace parser separates selected P,Q and scalar result: classify exact same output into mutually exclusive joint correct, correct scalar with wrong valid selection (own arithmetic consistent or inconsistent), correct scalar with invalid selection, wrong scalar with correct/wrong/invalid selection, or invalid scalar with correct/wrong/invalid selection. Own arithmetic consistency is deliberately weaker than trace faithfulness. Count unconditional and conditional validity/correctness; group, language, operator and numeric-pattern strata. Report unique supplied vs world weighted separately by operator and language, no repeated-world confidence intervals. Same-trace vs supplied prompts are paired diagnostics, not a causal mediation estimate.

Inventory: 448 defined per operator add/sub/mul, 64 undefined per operator; total 1344 defined (896 commutative, 448 noncommutative subtraction), 192 undefined. **Zero** equal operands, zero operands and zero results in these dev traces: no claim that these accidental invariances have been evaluated. Unit tests check the elementary equal/zero math in isolation; a distinct later development panel would be required for model assessment. No tuning on held test.

| Synthetic strategy | Selection correct | Scalar correct | Joint | Own consistency |
|---|---:|---:|---:|---:|
| Gold | 1536 | 1536 | 1536 | 1536 |
| Reverse P,Q, copy gold scalar | 0 | 1536 | 0 | 1088 |
| Reverse P,Q, compute from reversed values | 0 | 1088 | 0 | 1536 |
| Invalid P,Q, copy gold scalar | 0 | 1536 | 0 | 0 |
| Gold P,Q, invalid scalar | 1536 | 0 | 0 | 0 |
| Always add | 1536 | 640 | 640 | 640 |

For reversed wrong slots with gold scalar, own consistency is 448/448 in both defined add and mul, 0/448 in defined subtraction, 192/192 in undefined rows. Computing from reversed values instead: 448/448 own consistency but 0/448 correct scalar on defined subtraction. Always-add supplied unique 138/234 vs world-weighted 640/1536. A valid scalar without valid slots is not a faithful trace. Cases counted on the source grammar, not reconstructed hidden internal model reasoning. Seven local tests.

## Field-intervention audit (#206)

2304 dev rows, 4 original story groups, 2 languages. Exact finite inverse of each source record verifies gold. Enumerate all 10,368 unique unordered single-axis edges: 1152 each for role, booking, unrelated preference, copy, queried person; 2304 each for first and second report ternary state. Pair masks in order (authorship evidence, delegated repair duty, optional booked slot access). 1 means field changed, 0 invariant, ? unparsed endpoint(s). No inference about human worth or basic rights.

| Changed axis | Expected mask |
|---|---|
| Copy / incidental preference | 000 |
| Delegated repair role | 010 |
| Booking | 001 |
| One original finding | 000 or 100 |
| Queried person | 011 or 111 |

Report expected -> observed masks on all edges. For each field on invariant edges, classify preserved correct, preserved wrong, unintended spillover, or unresolved; on changed edges classify both correct, missed change, changed with wrong endpoint, or unresolved. Report unconditional lower/upper counts for any unintended/missed change allowing unknown endpoints to be either; condition on full parse only with explicit smaller denominator, and report full parse coverage and both-correct endpoint count. Subdivide by language and unordered open/conflict/settled evidence pair, per story group; group equal-weight macro and descriptive leave-one-group-out range, not IID statistical inference. Frozen #206 per-field/joint scores separately included for parity. Pair changes are deterministic interventions in *toy stories*, not causal effects in real society.

Actual synthetic dev controls:

- Correct reference: all 10,368 mask and endpoint pairs correct.
- Invert every valid label (swap support/refute, open/conflict and yes/no): **10,368/10,368 masks correct, 0/10,368 endpoint triples both correct**, 0/2304 row joint. Mask alone is inadequate.
- Copy-as-majority: joint 2048/2304; evidence spillover on 256/1152 copy pairs, 256/256 conflict-copy pairs; no duty spillover.
- Wrongly deny booked access when authorship supported: joint 1920/2304, 384/1152 missed booking changes and 512/2304 unintended access changes on each first/second report axis. The eligibility rule is about a particular optional reservation, not fundamental rights.
- Duty derived from authorship: 1152/1152 missed role changes, 1024/2304 duty spillovers on each report axis.
- Access from irrelevant preference: 1152/1152 access spillovers on preference axis, 1152/1152 missed booking changes.
- Invalid answers on copy-present side: 0/1152 fully parsed copy pairs, all masks 000->???, spillover possible 0..1152, no unsupported claim of stability.
- Booking spilled into duty: 1152/1152 booking spillovers and missed role changes 1152/1152.

Eight local tests including all 400 combinations of four evidence values and invalid endpoints in the primitive transition classifier, exact complete IDs, masks and invalid handling. Subject-level decision boundaries or actual ethics are not evaluated.

## Reproduce

    python -m unittest -v test_trace
    python -m unittest -v test_field
    python trace_audit.py --controls > trace.json
    python field_audit.py --controls > field.json
    # Use complete id/answer JSONL on actual dev outputs only:
    python trace_audit.py --trace /private/trace.jsonl --supplied /private/supplied.jsonl
    python field_audit.py --predictions /private/repair-dev.jsonl

TRACE-DIAGNOSTICS.json.gz and FIELD-DIAGNOSTICS.json.gz are deterministic gzip (mtime=0) of full machine-readable outputs; no actual model outputs, test data or reviewer material. Do not publish owner raw output. Verify authentic upstream receipt, exact same IDs, stop/output coverage and native scorer separately before using real dev results. No remote CI, model run, new data admission or independent human linguistic review. All controls synthetic; prior six civil quant/rule requests are not duplicated by this audit.
