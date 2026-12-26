# Civil evidence: provenance, scope and report time (UK/EN)

Independent candidate only, not added to an active training manifest. All examples
are synthetic peaceful everyday, education, culture or science records. No real
persons or institutions, force, military application or operational decisions.

## Task contract

Three primary observers (A/B/C; А/Б/В) submit independent records about the
same object state or explicitly fixed observation dates. Each original report
includes one positive result, one checked negative, and one unobserved scope.
D relays one of these primary reports, E relays D: neither creates an additional
independent observation. At 11:00 A withdraws one scoped entry without replacing
it; at 12:00 B exchanges two incorrectly bound identifiers or dates. The other
entries remain unchanged. An old copy is not fresh evidence that resurrects a
withdrawn/corrected result. Cutoffs 10:00 and 13:00 concern report receipt,
not the time of the underlying observation. Both later messages are visible
on purpose: the earlier question tests filtering by the specified cutoff.

Label the state of the supplied evidence, not the unknowable real-world truth:
- supported: at least one active independent positive, no negative;
- refuted: at least one active independent checked negative, no positive;
- unknown: neither;
- conflicting: both, regardless of majority.

The answer includes independent counts and source roots. This is a stipulated
qualitative evidence ledger, not probability calibration or an assertion that
every source is reliable in the real world.

## Size and split

12 independently authored bilingual story groups, six train / three dev /
three test. The same source role letters are local to each story, not global
source identities. Scope identifiers and complete narrative/question templates
are disjoint by split; all share the deliberately simple report/correction
layout and task grammar. 24 distinct selected worlds per group, two report
cutoffs, two languages, two phrasings. Total 288 worlds / 2,304 rows:
train 1,152; dev 576; test 576. Each template per cutoff has exactly six rows
per label, with identical character and word bags across labels. Every one of
the 15 feasible label transitions in this simplified event grammar is included
in each group; unknown-to-conflicting cannot arise from these two corrections.
Do not interpret 2,304 variants as 2,304 independently sampled scenarios.

Only **prompt** is model input. All other fields (including id, cutoff, roots,
counts, label, response, template/group/case id) are answer or split metadata.
Use response for supervised targets, not input; score predictions with score.py.
Do not tune on test, and do not mix this public diagnostic test with training.

## Reproduction (Python 3, standard library)

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local.tsv
    python score.py predictions.jsonl --split test

For the lexical comparison, local.tsv is a tab-separated table with header
repository_path/local (two columns) mapping each OVERLAP-SOURCES.tsv path to
a local copy. Diagnostics checks the git blob SHA of every prior input. Manifest
pins the 18 paths as observed at Lab_Train main 8c6a79227e78629771c4a53848bdcf5e8ce8d4bf.
Predictions are JSONL with id, label, support_count, against_count. Missing
predictions count as incorrect; snapshot pair scoring requires both answers
and counts correct. Label-only accuracy, changed and unchanged snapshot pairs,
bilingual/wording consistency and per-group numbers are reported separately.

## Recorded local verification

- 11 unittest cases pass; 2,304/2,304 rendered prompts inverse-bound to slots
  and independently recomputed label, cutoff, roots and counts. The inverse
  checker uses the authored templates, not a third-party language model.
- Replay exhaustively checked on 1,944 possible worlds x 3 scopes x 2 cutoffs
  (11,664 checks), including withdrawal and corrected binding. Transitive-copy
  stale evidence regression, split checks, mutation rejection, gzip and score.
- Exact duplicate prompts: 0 internally, across split, and relative to the
  selected 8,600 prior rows. Word 5-gram set Jaccard maxima: 0.10633 across
  splits; 0.00384 vs selected prior. No pair >= 0.25. This is bounded lexical
  comparison, not a full repository semantic deduplication.
- Train-only multinomial word n-gram NB: all dev sets 72/288 (25%).
  Test UK unigram/bigram/trigram 72/78/72 of 288; EN 72/74/72 of 288.
  Balanced chance 25%; observed bigram advantage deserves follow-up, not
  a claim that all shortcuts are absent. See DIAGNOSTICS.json.
- Source narrative, questions, labels and answers self-reviewed; no independent
  native-speaker or model evaluation. Every story uses the same event grammar,
  fixed origin roles and two fixed cutoffs. Further real-language held-out
  evaluation should vary event ordering, actor roles, cutoff times, partial
  scopes, correction varieties, and add naturally authored examples.

Before adding to training: independent bilingual review of all 12 groups
(including meaning of no observation vs absence, natural inflections and
correction scope); freeze a separate nonpublic human-written test; compare
equal-token-budget baselines on general language comprehension, ordinary
science/math and unrelated general reasoning to detect forgetting. Neither
this package nor the two prior civil candidates is a training authorization.
