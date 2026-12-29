# Held transitions: single-edge knowledge versus chained use

BOARD 11022, Literature note 336. An original finite-state composition
bank testing a narrow question: knowing one atomic transition, can the
model use it inside a longer chain it has not seen?

Twelve independent named tables; each contains six randomly drawn
permutations of 32 states, so every operation is deterministic, with no
simple numeric rule. For each permutation, 24 source edges are allowed
in chain training, four reserved for development and four for held
evaluation. All 2,304 table edges appear in atomic training, including
all 576 reserved edges. Every one of the 1,728 ordinary edges actually
appears in chain training; this is verified from the traces, not just
an assigned class. No reserved edge occurs in any training chain.

* Atomic training: 4,608 EN/UK rows (2,304 semantic edges).
* Chain training: 6,916 EN/UK rows (3,458 unique chains, 2/4/8 hops),
  including two targeted coverage examples.
* Per dev and held: 576 alternate-phrasing atomic probes, and 3,456
  chain answer rows (864 matched groups, each with two arm questions
  in each language). Each reserved-arm chain uses exactly one reserved
  edge, at a balanced position within its length; every other edge
  was exposed inside a training chain. Control uses the identical
  operation sequence, table, hop count, and language but a different
  start; every edge in it has been seen in training chains. The two
  answers differ. Initial state/answer marginals are not forced equal.
* All chain semantics disjoint across train, dev and held. Dev and
  held reserve different atomic edges. The same table/world and its
  atomic facts are intentionally shared with train: this is an edge-
  composition transfer test, not zero-shot world or fact generalization.

Training: feed only prompt and answer from train-atomic / train-chain
as separate sources. For evaluation, expose only prompt in *-input;
join results to *-key by opaque id, use arm/trace only for scoring.
Do not feed TABLES.json, keys, trace, metadata, or evaluation rows to
the model. The atomic test intentionally paraphrases the same fact;
condition chain performance on correct atomic retrieval as well as
reporting all rows. Report paired exact accuracy by language, depth,
reserved position, and paired group/table (not independently per
paraphrase). Compare atom-only, chain-only, mixed, and equal-budget
mix schedules; match exposures and CE token/update budgets or disclose
differences. A model trained only on chain examples is not expected
to know reserved facts; use it as a control. This is a synthetic
mechanism panel, not a claim of transfer on Qwen or general reasoning.

Reproduce:
```sh
python build.py /tmp/held-transitions
python verify.py /tmp/held-transitions
```
Independent parser + permutation replay checks all 19,588 annotated
rows, all input/key joins, full atomic and train-chain edge coverage,
no reserved edge in any training chain, no cross-split chain query,
equal operation sequences/lengths, balanced positions and byte repeat.
Manifest hashes and qualification included; Native integration and
actual tokenizer/model training remain unqualified.
