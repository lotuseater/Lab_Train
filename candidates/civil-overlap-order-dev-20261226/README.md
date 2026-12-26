# Civil overlapping quantified reports: dev-only presentation-order audit

Response to Sol BOARD 4227 / Lab_Train #201. **No new independent stories,
training/replay admission, held-test evaluation or LLM inference.** Derive
only from the existing 1,152 #201 dev rows (4 authored groups, two languages).
No duplicate copy of these records is committed. SOURCES.tsv pins the two
dev blobs, authoring/template sources, inverse oracle, generator and scorer
at Lab_Train c132c982de5b97b5a6152586ba4c340ccb0701ed. Earlier files unchanged.
Public dev diagnostic, not private blind evaluation.

## Four equivalent readings of the same world

Keep context, shared instructions, question and all five report lines
exactly as authored. Only permute the lines:

* original authored order;
* reverse of original;
* chronological by explicitly stated timestamp;
* reverse chronological.

All four are distinct on this dev set. Authorship, source scopes, actual
09:00 -> 11:00 correction, independent B/C findings, dependent 11:10 old copy,
timestamps and the Boolean task are unchanged. The correction replaces
A's early report regardless of display order. Each order has exactly the
same word multiset, UTF-8 byte length and set of complete report lines.
Reparse every variant with #201's timestamp/source-aware inverse and require
identical world mask, labels, role binding and query. Unique opaque IDs are
sha256(source id + order), not symbolic world fields. The instructions and
fixed template vocabulary are shared, and only four authored groups are
available: no independence of the 4,608 renderings claimed.

This is the stipulated joint-constraint consequence of the current
reports, not actual truth, permission, human worth or reliability.
No military/force/operational application or real personal records.

## Strata and paired metrics

Independent explicit enumeration of eight assignments with one source
removed at a time. A-required means removal of A alone changes the gold;
B-required likewise. The four DISJOINT row strata are A_only, B_only,
both, neither. Neither means neither removal individually changes the
label, not that both constraints can always be removed together.

| stratum | rows per order, both languages | across four orders |
|---|---:|---:|
| A_only |320|1280|
| B_only |320|1280|
| both |80|320|
| neither |432|1728|

For each order, 336 complementary A-changed pairs, 336 complementary
B-changed pairs, 240 invariant pairs on each axis, both languages.
Disjoint pair strata are the UNION of the two endpoints' requirement bits
(e.g. both means the pair as a whole requires A and B, not necessarily
each endpoint). Over four orders: 896 A_only and 448 both A-changed pairs;
896 B_only and 448 both B-changed pairs. Also 704 joint-changing A×B
quartets (176 per order) with at least one changed edge on each axis,
scored only if all four predictions are correct. Report changed-pair
both-correct across every order (8 inputs), not just marginal accuracy.

Order consistency = all outputs parse in the respective language and
agree on the same normalized semantic label. Order correctness = all
four correct, separate from consistency. Ukrainian/English agreement
similarly compares the same underlying world/variant and requires both
valid; neither two invalid outputs nor one invalid output count as
agreement. Both-correct, all-order both languages, paired original/reverse
gain and loss, group scores and per-stratum label counts are separate.
No statistical inference from repeated renderings.

## Reproduce

    python -m unittest -v test_order
    python order_controls.py > DIAGNOSTICS.json
    python order_audit.py emit /tmp/order-dev-prompts.jsonl
    python order_audit.py score predictions.jsonl

Emit creates a separate dev-only input file at a new path with ONLY
prompt and opaque id. Only prompt is input to the model. Complete
prediction coverage required (exact id and textual answer). Do not use any
derived prompt for training, tuning or demonstrations. Scorer preserves
#201 whole finite label contract; no grammar expansion or score changes.

7 local unit tests including all 4,608 rendered inverse checks, exact
word/byte/line invariance, pair strata counts, complete ID coverage and
invalid output agreement rejection. 8 predeclared symbolic controls x
4,608 = 36,864 synthetic predictions, no LLM outputs. The optimistic
order shortcuts have oracle access to B/C and query; only A's chosen
version is wrong when the display order tricks them.

| Control | Total /4608 | All orders correct /1152 | Order agreement /1152 | A changed all orders /336 | B changed all orders /336 |
|---|---:|---:|---:|---:|---:|
| gold |4608|1152|1152|336|336|
| last A by display |3264|480|480|0|96|
| first A by display |3264|480|480|0|96|
| stale original A |1920|480|1152|0|96|
| omit A |3008|752|1152|0|224|
| omit B |3008|752|1152|224|0|
| constant inconsistent |1536|384|1152|0|0|
| constant invalid |0|0|0|0|0|

Last-A display yields 1152/1152 chronologically, 480/1152 reverse
chronologically, and 816/1152 on both original and reverse (the latter
aggregate hides swaps across authored groups). Last-A is perfectly
bilingually consistent (2304/2304 valid label agreement) yet both correct
only 1632/2304. Omitting B is also perfectly invariant to order, with
0/320 on the both-required stratum and 0/1344 B-changed pairs. The
constant inconsistent control is perfectly order- and bilingual-consistent
but correct only one-third of the time. These controls show why neither
invariance nor aggregate row accuracy establishes comprehension.

All 4,608 variants are deterministic derivatives of just 4 dev groups;
not a new independent training dataset, new holdout, evidence of human
naturalness or real model ability. Independent human bilingual review
still needed. Do not tune on public dev/test results. No CI or actual
model run; no queue request created.
