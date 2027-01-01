# Predicate negation without brackets

Train on the 384 rows of train.jsonl.gz only. The 320 rows in held.jsonl.gz
are a fixed evaluation bank. Use as symbolic reading and reasoning tasks
alongside #518. The generator uses that package's builder with fresh seeds.
The domains share a designer, two forward conditional frames, binary
predicate names and underlying assertion vocabulary. Each English example
has a Ukrainian counterpart. An absent trait is a negative consequent.
The other query asks about an entity lacking premise evidence and must
receive unknown, regardless of the conclusion's polarity.

* Training contrasts true, false and not true. Hold out not false.
* In held, simple and nested reuse #518 expressions without parentheses.
  The not_false cell tests transfer of the modifier to a new adjective.
  The new_word and new_frame cells introduce unseen wording for a
  negation and for the conditional respectively. Keep these cells in the
  denominator when reporting overall scores.
* There are 16 train worlds and eight held worlds. Worlds group all query
  bindings, both underlying states, languages and wording variants.
  Examples share world structure and are not independent. Each held
  language has 40 true, 40 false and 80 unknown answers.

Run `python build.py` from this directory with reasoning-scope-13833
available next to it. Run `SOLVE=/path/to/solve_fields python verify.py`
using the main repository results/glue-args-13503 executor. Verified
all 704 formal answers, groundings, byte offsets and train/held separation
of the variable-masked focus clauses. Only prompts and standard spans are
reader inputs. Reserve kind, focus, base, depth, world and answer fields
for supervision or audit. Available for next reader and joint mixtures.
No active training job or manifest was changed.
