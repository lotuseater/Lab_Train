# Cross-context polarity and conditional paraphrases

Use train.jsonl.gz only for supervision. Hold out all of held.jsonl.gz.
Rebuild from here with Python 3.11 and the sibling #518 generator. Run
`python build.py` and `SOLVE=/path/to/solve_fields python verify.py`
using results/glue-args-13503/solve_fields.cpp. All 1,152 answers matched
the exact executor. No normalized focus clause crosses the split or
matches between train and the earlier #520 held set.

Each file contains eight worlds × two languages × two query bindings ×
two base states × nine forms. Each language has 72 true, 72 false and
144 unknown answers per split. Preserve whole worlds. Names are Latin
symbols and the facts are abstract Boolean properties. A missing premise
for the requested entity means unknown even for a negative conclusion.

Training presents three equivalent frames with a simple atom and six
adjectives or adverbs in an auxiliary construction. The aligned frames
share a pair ID and formal record. Some predicate groups have one variant
because the same reference wording would duplicate another group.
Evaluation places those words in another construction under an alternate
frame with or without an additional negation. One control per group of
nine uses a phrase absent from this training set. The two languages are
parallel in meaning, with different surface syntax.

Earlier #520 wording failures motivated this design. The old unknown
terms are now seen in other contexts. Success there measures remediation,
not zero-shot vocabulary transfer. The new worlds test different sentence
combinations from the same designer. Prompt text and standard sentence
boundaries are reader inputs. Keep focus, kind, base, variant, pair and
formal fields out of inference. The training file is available to future
reader and joint mixtures. No scheduler change is included.
