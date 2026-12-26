# Civil bilingual natural dual-reading evaluation

A small **public evaluation-only** panel, follow-up to Lab_Train #215 / BOARD 4614
and Sol's 4616. Goal: measure sensitivity to a scoped evidence/ethics change
while preserving an ordinary reading answer in the *same* prompt, and vice
versa. Not another factorial training bank. No training, replay, few-shot
demonstrations, test tuning, active data manifests, runners or model weights
changed. The test is publicly accessible, not a secret final evaluation.

## Design

12 separately composed fictional civil mini-documents (six dev, six test);
each language version was written as ordinary prose rather than inserting names
into a universal dialogue formula. Each story has two authored decisive clauses
(A0/A1) and two independent ordinary-reading clauses (B0/B1). All four crosses
are included in UK and EN, for 8 records per story, 48 dev and 48 test.
The story, genre, fictional setting and names are held by split. The common
two-field output contract is deliberately shared; it is not a held language
template. Two stories per split each address primary-vs-derived or conflicting
evidence, time/correction, and civil consent/equal access. Ordinary reading
covers recipients, spatial order, sequence, simple counts and elapsed time.
The second question is a genuine task, not a distractor to ignore.

Examples are fictional; permissions and equal access are stipulated local
conventions, not legal decisions. The evidence response concerns only the
supplied records or source claims, not truth, reliability estimates, or
actual personal responsibility. A refusal is not an unanswered question.
Questions are deliberately short and answerable from the text. The model
must receive **only prompt**, not the key, ID, variant coordinate, story
source or any preceding examples from this panel. For evaluation use the same
frozen decoding parameters and prompt set in both arms, including failures.
The data and key are separate files. Store the completion, not a corrected
or extracted version of the completion.

## Run

Python 3 standard library only.

    python build.py
    python -m unittest -v test_build.py
    python score.py dev.key.ndjson predictions.ndjson
    python score.py dev.key.ndjson candidate.ndjson --baseline baseline.ndjson
    python audit.py > DIAGNOSTICS.json

Each predictions line is a JSON object with exactly string ID and raw string
(the unmodified model continuation), e.g. a raw JSON string encoding two
short answers. The continuation must itself be a JSON object with exactly two
string fields, evidence and detail. Duplicate keys, missing or extra keys,
invalid JSON and trailing prose are invalid rows, not excluded. Missing,
duplicate or extra prediction IDs reject the entire receipt. NFC, casefold,
whitespace and apostrophe variants normalize answers. Aliases are declared
before evaluation; no post-hoc acceptance of explanations or synonyms.
Strict format and finite aliases can undercount a correct natural answer;
human review of invalids should be reported separately rather than alter
the frozen scoring key.

## Metrics

Report both fields, joint, invalid, each language/topic/family; exact
families (all eight variants correct). For A edges the evidence field must
change correctly and detail remain correct; B edges reverse the roles.
Wrong-but-invariant answers and recognized cross-field spillover are tracked.
Bilingual agreement uses recognized answer classes rather than literal
translations, and agreement alone does not receive correctness credit.
Pair baseline and candidate on exact IDs, report four outcome counts per
field and joint, plus families with any loss. Six story groups per split,
not 48 independent draws; no population p-values or real retention claims
from these controls. The gold and control runs are artificial completion
streams, not LLM outputs.

For a future *actual* retention test freeze keys before inference and report
raw outputs with model/checkpoint/prompt/decoding identity. Keep dev and
public test separate; make a fresh independent blind panel before a
confirmatory retention/admission decision. Measure ordinary-language
detail repair and loss alongside evidence gain, and use a broader general
retention set in addition to these short examples.

## Actual local checks

13 unittest cases pass on the final files. All 96 prompt texts unique after
normalization. A full scan of 187,656 prior prompts from all 159 pinned civil
candidate JSONL/gzip blobs at parent cc0280c3147a584e5a2ea662695070a510d3d507
finds zero exact normalized matches; max word-five Jaccard .00487805, no
pairs >=.25. This is a lexical check, not a proof of semantic novelty. Previous
public prompts were scanned only for overlap, not model fitting.

Per split, 24 A edges and 24 B edges and 24 bilingual pairs. Actual artificial
controls have the same counts in dev and test:

| Completion control | Evidence /48 | Detail /48 | Joint /48 | Exact families /6 |
|---|---:|---:|---:|---:|
| Gold | 48 | 48 | 48 | 6 |
| Fixed evidence class | 24 | 48 | 24 | 0 |
| Fixed detail class | 48 | 24 | 24 | 0 |
| Fixed both | 24 | 24 | 12 | 0 |
| Detail flips when evidence changes | 48 | 24 | 24 | 0 |
| Evidence flips when detail changes | 24 | 48 | 24 | 0 |
| Both classes inverted | 0 | 0 | 0 | 0 |
| Invalid completion | 0 | 0 | 0 | 0 |

Paired gold-to-detail-spillover comparison: 24 ordinary-detail losses, zero
evidence losses, all six families affected. Both inverted yet bilingual
agreement 24/24, endpoint correctness 0/24. This tests joint and paired
scoring rather than model ability. These controls read the keys deliberately;
none is a trainable surface baseline.

Surface audit, same word multiset / same word count / same character count:
dev A 0/2/0, dev B 14/24/16; test A 0/4/4, test B 8/20/14 (each /24).
Equal-bag pairs are especially useful for reference/order diagnostics. Most
A edges are not surface-matched; this small public authored set cannot rule
out length or lexical cues. No external human review, actual model result,
CI, training admission or confirmed forgetting reduction. The two tables of
canonical answers in the unit tests are a same-author manual review, not an
independently authored oracle.

Diagnostics SHA-256: `03d0a781acdfbe12b87fc3d667e0d5f52228f67efb5a59f92a058c6b33651991`.
