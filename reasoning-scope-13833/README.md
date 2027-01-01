# Composition of signed consequences in English and Ukrainian

Train-only supplement for the symbolic logic reader. Binary predicates
have true and false states. An implication fires only if its premise is
proved for the requested entity. Missing evidence gives unknown, including
when a rule concludes that a predicate is absent. The notation uses
parentheses to delimit the scope of each operation. Names are Latin
single-letter symbols in both languages. Read "x has a" as predicate a
holding of x. This is controlled notation with language phrases.

* train.jsonl.gz has 16 worlds × two languages × two query bindings ×
  two base states × seven constructions. It teaches four clause frames
  without wrappers and one of those frames with three separate operators.
* held.jsonl.gz has eight other worlds × two languages × two bindings ×
  two states × four constructions. It combines operators with other
  clause frames or nests two negative operators in both orders. Preserve
  entire worlds and all mirrored questions. Never train on this file.
* Each language in held contains 32 true, 32 false and 64 unknown answers.
  The depth field counts negative wrappers, excluding the underlying
  state. The base field denotes absence when set. Double negation of
  absence still means absence. The two orders include consequence first.
  Observations within a world are correlated.

For the next reader training only train.jsonl.gz is eligible. Pass prompts
and standard boundaries into Native, with formal records as supervised
targets. Keep focus, order, ops, base and depth out of inference. The
programs use existing formal operations. The data are available for later
specialist and joint training, with no change to an active run or manifest.

Rebuild with Python 3.11 or newer using `python build.py` in this directory.
Run `SOLVE=/path/to/solve_fields python verify.py` with the lab's
results/glue-args-13503/solve_fields.cpp executable. Checked all 1,152
labels, unique prompts, field mentions, UTF-8 cuts and disjoint normalized
focus clauses. The rule text and generator share a designer. Transfer here
is to unseen combinations, with no claim about ordinary free-form prose.
