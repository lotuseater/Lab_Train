# Reasoning revision · 20 December 2026

This selection rebuilds [the complete 21-topic candidate](../practice-20261220/COMPLETE.md)
with **102,018 training prompts and 1,402 public checks**. Use a single export.
All changes apply to future selections. Existing checkpoints may already have seen
the old evaluation problems.

## Reproduce

Use a full checkout, Python 3.12 with assertions enabled and Node.js 24.

```sh
set -eu
python3 -B -m unittest -v test_refine test_inventory test_statements test_conditional test_quantifiers
python3 -B refine.py /tmp/edu-refined > /tmp/refined-report.json
cmp REFINED.json /tmp/refined-report.json
```

Use a new destination. The optional arguments `--source PATH` and `--check PATH`
select a cached complete.py export and the original 15 December public check file.
The builder verifies both inputs. Without these flags it replays the pinned sources.
The [manifest](REFINED.json) hashes uncompressed outputs. The command checks those
hashes and the three compressed mirrors before publishing the directory.

- Use only `train.jsonl` for training. Preserve any system instruction and use
  prompt and response as the user and assistant turns. Keep metadata outside the turns.
- `check.jsonl` contains the 762 previous checks followed by 640 public exercises
  with reference answers. Keep them separate from training. They cover 19 topics in total.
- `weights.json` is unchanged. `selection.json` records digests and counts.
- `changes.jsonl` includes previous revisions and [the current log](edits.jsonl.gz).
  For each revised row, `revised_from` links to the immediate input ID. A historical
  parent ID, if present, retains its earlier meaning.
- [Training additions](delta-train.jsonl.gz) and [check additions](delta-check.jsonl.gz)
  are already included. Appending these files to an older export skips the exclusions.

The builder separately hashes the raw ordered JSONL lines for **8,280 Values and
1,120 Politics records** against the input from #134. Any text, label, metadata,
ordering within a topic or membership change fails the build. Neither topic has
new exercises or checks here.

## Probability audit

The earlier selection had 7,403 legacy probability rows screened by prompt and ID.
Of those, 6,371 describe lamps. The other 1,032 use Boolean variables or object tags.
The tests enumerate the latter tasks before and after clarification. They verify the
answers, without claiming a general equivalence test across problem families.

For the lamps, [the reader](lamp_review.py) reconstructs conditional tables, evidence
and the requested event. It sums integer weights for the queried event and its
complement over the necessary ancestors. An [independent reader](../all-topics-20261215/test_reason.py)
sums over the full graph. All 7,013 legacy lamp answers, including 642 logic verdicts,
and 5,795 bw1 answers agree with recalculation. The legacy rounding rule uses even
ties (124 cases). The bw1 instructions round ties upward.

The reference is the held-out lights portion of [worked-v2](../../../reasoning-worked-v2/README.md).
The 68 distinct ancestral graphs expand to 479 keys under consistent binary state
reversals. Each reversal complements that node's rates, flips any observation and
swaps that axis in each child table. Renaming nodes, requesting the complement
or changing the final answer format does not change the underlying two masses.

| Action on #134 training | Rows |
|---|---:|
| Exclude legacy lamp matches under renaming, ancestor pruning and query polarity | 1,615 |
| Exclude additional bw1 state reversals | 906 |
| Exclude other members of those bw1 clusters | 99 |
| Retain and clarify inventory questions | 2,827 |
| Retain and clarify Boolean clauses | 1,101 |
| Retain and clarify overlapping tags | 973 |
| Add training examples | 3,200 |

The 2,521 matches count rows, with repetitions across problem instances. This
conservative exclusion includes trivial one-node priors. Equal numerical answers
alone do not cause an exclusion. The screen cannot prove independence from
private tests, arbitrary algebraic transformations or previous model exposure.

## What the examples teach

All 4,901 clarified prompts keep their original answers. The Boolean and tag tasks
separate the claim from the premises, scope the negation and define the uniform
sample space when probability is requested. Inventory words are formal tags.
A rule can establish a tag even if the initial inventory did not list it. All
1,330 former proof requests had affirmative answers. The shared conditional
instruction now covers 1,330 affirmative and 473 negative cases, with 749 affirmative
and 275 negative cases in the short format. The classes remain unequal.

| New bilingual family | Train | Public | Verification |
|---|---:|---:|---|
| Preset card outcomes | 1,920 | 384 | Two decks per group keep observed rates fixed. Only the imposed-mode probability changes. Recount joint and both conditional events, including undefined denominators. |
| Quantifier scope | 1,280 | 256 | Swap a known zero and one. Enumerate all ten completions, then compare each claim with its negation and the opposite scope. |

Translations, paired tables and all questions derived from one group stay together.
The card split reserves two groups per block of twelve. The reading split uses
the inherited group hash order. Score the displayed counts and satisfying sets as
well as the last answer. Some verdicts can be inferred without enumerating the sets.
These are public template-based checks. Further evidence is needed for blind
generalization, tokenizer lengths, answer masks, actual topic exposure and model quality.
Source attribution and use constraints remain as in the [core review](../practice-20261220/README.md).
