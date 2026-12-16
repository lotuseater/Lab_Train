# Exact composite-function overlap audit

This follow-up does not change the PR14 source rows or manifest. It analyzes the existing 144 ordered cases by composing sparse polynomials in x,y with exact integer (BigInt) coefficients. Canonicalize the composite function under the eight signed axis permutations, both with and without the starting point. Connect entire existing groups whenever any ordered case shares a key. These are stronger split diagnostics than the original unordered-operation grouping.

| Equivalence | Distinct keys | Connected groups | Largest component |
|---|---:|---:|---:|
| Exact composite function, ignoring initial point | 81 | 52 | 7 |
| Composite function up to signed coordinate conjugacy, ignoring initial point | 63 | 44 | 7 |
| Composite function and initial point up to conjugacy | 97 | 66 | 3 |

Of 36 groups with identical final states after the adjacent swap, 34 have exactly the same composite polynomial; two only agree at their selected initial point. Both kinds are useful, but should be distinguished in a new private test. The stricter function-conjugacy audit finds 72/144 ordered cases in cross-group collision buckets. This is not measured train/test contamination: all original rows remain training candidates. Use the component membership in COMPOSITE-AUDIT.json if creating any function-disjoint split; for fresh blind evaluation, also compare newly generated keys to the entire public corpus. There are only finitely many pure rotation/reflection composite maps, so report seen-law generalization at unseen starts/order/length separately from unseen composite-law transfer. Do not demand impossible function-disjoint splits for that family.

The exact no-quadratic shortcut is correct on all 48 periodic cases, 7/48 polynomial and 26/48 mixed cases. In particular, mixed depth-2 cases score 12/16 under this shortcut, so merely calling a case mixed does not guarantee that a quadratic operation occurs or influences the answer. Include independently generated mandatory nondegenerate quadratic strata; preserve ordinary controls. Reverse-order scores also vary by family and depth. No inference/model accuracy is implied.

Run from the candidate directory: `node audit_composite.cjs`. The wrapper verifies the original groups.json SHA-256. The measured V8 execution and a separate readback invocation (fixture I/O/hash adapter, source blob checked) reproduced 3,749 assertions and identical result payloads, including all 144 known final states and 3,600 direct-arithmetic stencil checks. A native Node CLI run was not performed. The audit is a diagnostic of these public candidate groups only, not full corpus deduplication, license clearance, or pack admission.
