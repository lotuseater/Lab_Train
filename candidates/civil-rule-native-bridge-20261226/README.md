# Civil rule dev native receipt bridge (#2787)

Response to evaluation BOARD 4221. Add-only dev diagnostic. No new corpus
rows, training/replay, test inference, model execution, or earlier score
changes. Native #2787 merge commit 43687e04e5726082b01ffd956443fb162aa798b8
is pinned in LAB-SOURCES.tsv with the original paths, local filenames and
Git blob SHAs. SOURCES.tsv pins Lab_Train c132c982 and #199 dependencies.

Provide the exact Lab files under PATH as named in LAB-SOURCES.tsv. All
ten retrieved files are hash-checked before the fixture audit. Source bytes
must equal decompress(#198 dev.jsonl.gz). Check exact 224 rows/IDs,
every fixture/key field, order sha256('civil-rule-dev-v1|' + id),
all eight families, 16 groups, 32 story-language units, 7 worlds each,
source/panel/key SHA256 and manifest counts. Rendered prompts are additionally
checked through the existing independent truth-table inverse. Do not regard
construction tests as independent linguistic review.

    python rule_bridge.py --lab-dir PATH
    python -m unittest -v test_rule_bridge
    python rule_controls.py --lab-dir PATH > DIAGNOSTICS.json
    python rule_bridge.py --lab-dir PATH --result RECEIPT.json

A wrapped actual receipt needs an explicit --compare-pointer. Require
all exact IDs, prompts, reference strings and BOTH raw answers; no
partial or context-cut result. The actual #2787 seven-row smoke fixture
is rejected as incomplete (not a genuine model receipt). All stop reasons
are unknown under this schema. No clean-stop claim.

The #2787 eval_panel.h and paired_compare.h are byte-identical to #2767;
reuse #199 C++23 compilation and text transport, but explicitly read EVERY
rule row as logic. Report native-correct, frozen whole-correct and first-atom
correct separately. Paired original/trained transitions by row and
authored story; native stale-base count. Pairings are the registered
base/changed, base/irrelevant, missing/partial_decided, perm_a/perm_b,
plus disjoint asymmetric and symmetric permutation strata. The independent
transition/group report does not replicate a native release verdict;
conditional IID bounds are only hypothetical design sensitivity.
The 224 rows/32 story-language pairs are not independent stories.

## Results

Three local unit tests passed. The source was byte-exact (sha256
7a3a48200c1a989537a6a48030fe3a87082b133109823abfcd00da67e67a81af);
all 224 fixture rows and keys, hash order and manifest checks passed.
Six synthetic controls x 224 = 1,344 outputs, real pinned C++23 grader
compiled using the existing #199 wrapper. No actual LLM receipts.

| Synthetic control | Native /224 | Whole /224 | Missing+partial both /32 | Asym permutation both /20 |
|---|---:|---:|---:|---:|
| Gold |224|224|32|20|
| Unknown whenever a property is missing (oracle elsewhere) |192|192|0|20|
| Reuse permutation A answer for B (oracle elsewhere) |204|204|32|0|
| Gold then contradictory second line |224|0|32|20|
| Gold in opposite language |224|0|32|20|
| Replace Ukrainian unknown with nevidomo |208|208|16|20|

The 12 symmetric permutation pairs remain correct under the count cue.
These optimistic controls isolate the errors, not real models or realistic
baseline learners. The third illustrates that >91% row accuracy can still
give zero asymmetric joint correctness. Native language-agnostic reading
does not establish bilingual output quality. In the actual #2787 pinned
header the Cyrillic 'невідомо' is recognized; ASCII 'nevidomo' is not.
The 16 replaced Ukrainian unknown answers were rejected (check code and
synthetic output; BOARD 4221's transliteration description should not be
treated as a guaranteed accepted spelling). Keep the official native
grader unchanged; inform evaluation of the exact difference.

No independent human review, CI, model output, test evaluation, or
new dispatch. Follow the three existing rule requests rather than duplicating.
