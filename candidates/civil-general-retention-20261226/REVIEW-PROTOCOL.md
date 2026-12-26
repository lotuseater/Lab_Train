# Independent review of civil bilingual prompts and answers

This is the concrete first review packet for the frozen 360 general
retention examples. It does not replace the much larger 235 candidate-group
semantic and language review still required. All 360 are evaluation-only;
neither gold nor reviewer answers are training/replay material. Public
diagnostics are not secret held-out tests.

## Stage 1 — blind independent solutions

Obtain two independent reviewers per language, ideally fluent/native
speakers for Ukrainian and English and familiar with elementary logic.
The same bilingual reviewers can cover both languages in separate passes,
but must not compare answers or see source gold before locking their
individual review. If a reviewer has seen this repository's answers,
record the exposure and do not call that review blind. The author of the
corpus should not serve as the independent reviewer.

    python review_packet.py emit --split test --language uk > blind-test-uk.jsonl
    python review_packet.py emit --split test --language en > blind-test-en.jsonl

Repeat for dev. Each packet 90 rows, opaque deterministic review_id,
prompt only (no gold, labels, world, group metadata). These IDs are
answer-blinding identifiers, not access controls; related variants remain
recognizable in prompts. Keep reviewer responses separately and preserve
hashes of the packet and immutable completed files, record language
competence, version and prior exposure (avoiding personal sensitive data).
Reviewers solve each prompt as written, then record JSONL:
- review_id (copy exact ID), answer (independent concise string; state
  uncertainty or impossibility explicitly rather than invent a fact).
- naturalness: natural / minor / major (register, grammar, inflection,
  word choice, translation-like phrasing).
- interpretability: unambiguous / ambiguous / invalid (including wrong
  premise, missing condition, competing answers, inappropriate inference).
- note: brief rationale; mandatory if either rating is not ideal.

## Stage 2 — agreement and adjudication

    python review_packet.py triage --split test --language uk --review-a a.jsonl --review-b b.jsonl

Triage validates exact packet IDs and fields, reports row/group agreement,
known finite answer-class agreement vs exact text agreement, both-align
under v2, naturalness and interpretability, and flags cases for adjudication.
Two unrecognized strings are not assumed semantically equivalent even if
identical. Agreement with existing gold is not proof of correctness.
No automatic relabeling. An independent bilingual adjudicator compares the
locked solutions, actual prompts, gold and proposed aliases; adjudicate
all flagged groups and inspect a prespecified sample of unflagged groups,
including meaning-preserving and changed-answer siblings. Compare translations
and original propositions item by item; keep judge decisions separate from
the parser and identify original defect vs harmless inflection vs unsupported
format. Record decision and reasons; leave disagreement unresolved if needed.

## Stage 3 — transfer and retention

Only after this first review, extend blind sampling to complete story
families across the 15 candidate packs and 672 new joint-alternatives
evaluation prompts. Review all held groups first, and select training-group
families across domains/languages and semantic operations (provenance,
negation, time, ambiguity, equal dignity, nondiscrimination, individualized
consent/responsibility); include meaning-preserving and meaning-changing
siblings, independently composed paraphrases and distinct sources. Report
counts by authored group; no automatic independence claim from translations.
Prioritize cases where label is unchanged but referent, root or evidence
scope changes. Independently author nonpublic confirmatory stories before
model assessment. No military, force, operational or targeting material.

Keep published scores and files frozen. If genuine error is found, produce
a new version, auditable changed IDs, adjudications, and reevaluate all
compared arms on the same frozen version, rather than editing results or
using test scores for model selection. General retention and matched-budget
same-parent controls remain separate from task diagnostics; three-arm
manifest protocol and fixed seed/decoder/truncation rules remain in force.
The included tests use only synthetic annotations; no independent reviewers
have completed this packet.
