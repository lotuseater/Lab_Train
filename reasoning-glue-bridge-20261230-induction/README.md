# Learning operator meanings and grammatical roles

This is an extension of [Lab_Train #395](https://github.com/lotuseater/Lab_Train/pull/395).
Use its sibling reasoning-glue-bridge-20261230 from revision
f38837c59ba2a700b9dbb12dd2a36e0be76f19e7 as PRIOR. Synthetic public English
examples with single-letter variables. No blind or externally sourced tasks.

## Training and evaluation boundaries

* examples.jsonl has four one-step demonstrations per candidate word.
  The focus field identifies the word in the example. The answer is observed.
  No class label or dictionary is needed by the learner. Read operands A then B.
  The examples cover integers and Boolean values. All probability problems are held.
* syntax.jsonl teaches 64 shallow arithmetic phrases. The prior pack contributes
  80 prefix arithmetic lessons. Only use the distinction between labels >=2
  (operator) and 0 (annotation) at candidate words. 1 denotes a variable.
* pre and post each hold 32 matched three-variable lessons, differing in the
  position of the irrelevant label. Their control projections nested and flat
  keep both operator occurrences and remove annotations. Use just one variant
  per ablation. The latter two have no answers and are excluded from replay.
* mixed, long, cross, confirm are **evaluation only**, including all keys.
  Every domain has 36 worlds in each panel and four phrasings per world.
  The first three keep the same program. The fourth reverses the children of
  the root with their annotations, holding the word multiset fixed. Roots are
  subtraction or material implication. Worlds are conditioned on the reversal
  changing the answer. This is a stress test, not an unbiased population estimate.
  Each probability tree uses independent events, each exactly once.
  Prefix code uses * for product/AND, + for sum/inclusive OR and > for
  subtraction/implication. The code is reference data only.
* The generator contains evaluation semantics. Never import it into the learner.
  Test inputs have only ID and prompt. Audit uses separate evaluation code and
  sums assignment masses to check probability answers.

Run from this directory with Python 3.12

```sh
python3 generate.py
python3 ablations.py
python3 audit.py "$PRIOR" /tmp/induction-train.jsonl
```

The last command checks for overlap with the prior pack, verifies targets and
writes just 200 training examples (72 demonstrations, 64 syntax, 64 order)
with answer text for Stage C. It strips labels, codes and focus fields.
The specialist and B2 still use the prior native bank. These expressions do
not yet have a compatible native record type. Keep them out of typed loss.
The same training pack cannot be used to claim unseen synonym or order
transfer after replay. The standalone reader controls use narrower subsets.
