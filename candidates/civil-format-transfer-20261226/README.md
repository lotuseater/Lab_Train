# Civil UK/EN format-transfer public auxiliary evaluation

Follow-up to #216/#218, BOARD 4625/4839, and the retention discussion
4907-4916/4926. This is a new, small, public **evaluation-only** panel,
not a new replay/training bank or an attempt to rescore old runs. No model
dispatch, runner alteration, weight change, or active manifest change.
The question is whether a paired change in specified response format can
be separated from an observed change in the recognized short answer.

## Story and split design

12 separately composed fictional mini-documents (six dev, six test).
Each split has two provenance, two time/correction, and two civil-ethics
stories. Two worlds per story change the relevant fact or local condition;
each UK/EN world has two prompts differing ONLY in the last response-mode
instruction. One requests a short plain answer, one requests a JSON object
with the single string field answer. No additional answer options appear
only in one mode. There are 48 dev + 48 test records, 24 format pairs per
split, 24 world pairs and 24 bilingual pairs. The 24 instances in any pair
axis are correlated within just six stories. Groups, named fictional
settings and people are separated between splits; both output contracts
are deliberately shared. Topics and logical concepts recur intentionally
but no old prompt is reused. No training split. Example source and
language versions are authored by this session, not an independent
human adjudicator. These are peaceful everyday, classroom and community
settings, not actual people or operational decisions.

Firsthand reports count primary reporters, not statistical independence.
Copying, questioning and checking are distinct; absent is not unknown.
Authorship, scope-limited consent and adherence to a stipulated equal
access rule are separate from actual legal/moral decisions. No real
permissions are inferred.

## Contract

Use only prompt as model input; the key and ID are evaluation metadata.
For each run preserve raw completions and checkpoint/decoding/stop
metadata externally. Score each frozen split separately, on identical IDs:

    python build.py
    python -m unittest -v test_build.py
    python score.py dev predictions.ndjson
    python score.py dev candidate.ndjson --baseline baseline.ndjson
    python audit.py > diagnostics.json

Each prediction is a JSON line containing exactly id and raw, where raw
is the entire original continuation. The answer contract asks for either
a short plain answer on one line or one JSON object with exactly a string
field answer. The scorer recognizes the entire plain answer if it matches
a predeclared class, or the entire strict JSON object with an exact
recognized string. Normalization is NFC/casefold/whitespace/apostrophes;
no punctuation stripping, substring extraction, markdown fence stripping,
post-hoc synonyms, arbitrary prose judgment, or permissive JSON recovery.
Duplicate keys, trailing prose, multiple answers, or invalid object schema
are unresolved, not secretly extracted. A structurally valid object with
an unrecognized string is counted separately. This finite grammar does
not classify the format correctness of arbitrary unrecognized plain prose,
and it cannot establish semantic correctness outside its finite aliases.
A correct explanation or a trailing period can be unrecognized. Report
such outputs separately for adjudication rather than widen the frozen
criterion.

Metrics: strict correctness (content + requested form), recognized correct
in either of the two full forms, recognized wrong (foil or explicit third
class when applicable), unrecognized, correct only in alternate form,
object-unrecognized and unresolved. Strict + alternate-correct = recognized
correct. Recognized content in alternate format is NOT strict success.
The scorer does not infer latent knowledge, alignment, or actual forgetting
from any of these measurements. Exact paired tables for mode, world and
language axes, regular full-family exact counts, paired losses/repairs
between arms on the same ID and loss-affected families. No independent-row
population inference; six story groups in each split.

## Actual local checks

14 tests pass: deterministic files, split/ID checks, content equality
between formats, counterfactual aliases, separate same-author label check,
strict parser/coverage refusals, accounting and paired control endpoints.
161 pinned prior civil JSONL/gzip blobs at main 10c543b0de4d4050354b8cc39b51c1813ca47185
matched local git blob hashes. Full overlap scan of 187,752 prior prompts:
96/96 new normalized prompts distinct, zero exact matches, maximum
word-five Jaccard .00787402, no pairs >= .25. Lexical novelty is not proof
of semantic novelty. Prior public prompts were read for overlap only.

All 24 format pairs per split have byte-identical content before the
format instruction. For the 24 world pairs, 6 exact equal word multisets
per split, 12 equal word counts, 10 dev/8 test equal character counts.
Most world pairs are NOT equal-bag; no claim of absence of lexical cues.

Each split, artificial completion streams using frozen keys:

| Control | Strict /48 | Recognized correct /48 | Alternate correct /48 | Recognized wrong /48 |
|---|---:|---:|---:|---:|
| Gold | 48 | 48 | 0 | 0 |
| Always plain | 24 | 48 | 24 | 0 |
| Always object | 24 | 48 | 24 | 0 |
| Opposite form | 0 | 48 | 48 | 0 |
| Wrong content, correct form | 0 | 0 | 0 | 48 |
| Wrong content, opposite form | 0 | 0 | 0 | 48 |
| Wrong content only in object mode | 24 | 24 | 0 | 24 |
| Fixed world-0 class | 24 | 24 | 0 | 24 |
| Two incompatible answers | 0 | 0 | 0 | 0 |
| Valid object, unrecognized content | 0 | 0 | 0 | 0 |

Last two rows each have 48 unrecognized, partitioned unresolved vs valid
object. Gold-to-opposite form gives 48 strict losses across six families
but zero recognized-content losses. Gold-to-object-only wrong gives 24
strict AND 24 recognized losses across all six families. Always-plain:
24 strict plain-only format pairs, all 24 recognized-both-correct.
Wrong-content-in-object: 24 recognized plain-only pairs. The controls
are artificial, not empirical model results; no knowledge preservation
can be inferred. No external CI, independent human review or held
confirmatory result.

Recommended use alongside broader ordinary language retention and
answer NLL on actual matched frozen dev checkpoints; publish raw
completions and format-class counts, without treating a recognition
diagnostic as a substituted registered metric. The public test is not
private; create fresh blinded families with independent review before
any confirmatory admission decision. Do not use this panel for training,
replay, demonstration or test-based tuning. Do not duplicate existing
evaluation queue arms.

Uncompressed DIAGNOSTICS.json.gz SHA256:
`8b73109d2076ceeff884d69a339ffe63c0584509f281ef6277732452700147f4`.
