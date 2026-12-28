# Formal Stage C attention scale screen

Separate held-only English compare set for BOARD 8044. It uses the existing
Lab formal-v1 problem generator and its six held templates per slot, with a
new seed and a fixed opaque-ID order. It carries the same prompt, formal,
answer, worked, statements, question and end-offset fields as existing
formal-v1 rows. The file contains no training split. Pair every arm on the
same file checksum and keep metadata and answers outside the model. This
screen complements the bilingual free-answer panel in #283 and the separate
direction and witness diagnostics in #278 and #279.

| Subject | Short worlds | Long worlds |
| --- | ---: | ---: |
| Logic | 1,024 | 1,024 |
| Looking ahead with chance | 512 | 512 |
| Counts | 512 | 512 |
| **Total** | **2,048** | **2,048** |

Of the 1,024 long logic worlds, 358 have a shortest proof of 7 rule rounds,
325 have a shortest proof of 8, and 341 remain unknown. Each logic length
cell has 342 true and 341 false rows. The Python depth check works from the
recorded signed rules, with both antecedents required for a conjunctive
rule. Depth is undefined on unknown rows. Ahead and counts use the Lab's
long size ranges and should be reported separately from proved logic depth.

No canonical record duplicates were detected within the panel or against
the named formal-v1 train, shown, dev, words and long files. The canonical
check ignores statement order for logic and chance and preserves it for
counting, where event order can matter. It does not exhaust semantic
equivalence across renamed or paraphrased problems. The existing C++ exact
engine independently passed **4,096/4,096** formal answers. It checks the
formal records, while the pinned template renderer and boundary checks
qualify how their text is exported. There is no language-model result.

The files use the Lab-generated license and pin the source revision and
hashes. The [context audit](QUALIFICATION.json) counts every raw and pinned
Qwen chat prompt. Raw maxima by subject and length range from 156 to 246.
All rows fit 512 with a 64-token chat generation reserve. For matched
experiments spanning both panels, #283 requires the larger 768-token budget.

The existing gold-bearing native row file is a compare-set artifact. Use
only each row's prompt at inference and report exact record, exact whole
free answer, and their intersection separately. This fixture is ready for
reader wiring. It has not been used to drive the Stage C model code or a
Native queue request. The benchmark shares an established grammar, so use
its observed paired discordance and independent confirmation to judge
power and generalization.

## Fixed evaluator key

The [answer-only key](eval/eval-key.jsonl.gz) preserves all 4,096 native
IDs, worlds, answers and row order. The only field mapping is native
subject to evaluator family. The key deliberately carries no prompt, worked
answer or formal record. Keep it off-model. Use the native ordered-record
metric separately, since event order can matter for counting.
The [key manifest](eval/EVAL-KEY.json) pins its source and compressed and
uncompressed bytes. The key is outside the frozen data directory. Rebuild it
with eval_key.py.

The existing integer-only mode of the #283 C++ screen must not score
this key. Native #284 answers include true, false, unknown and percentages.
Use a whole-answer text mode fixed before reading any arms. Keep all
4,096 generated answers separate from teacher-forced results and the
64-row generation sample. Preserve generated_tokens, elapsed_ms, prompt
tokens and the stop reason in free-answer receipts where available.

## Reproduce

Use a checkout of the Lab at the source revision in the manifest. The
fixture uses the exact files there, verified before generation.

```sh
g++ -std=c++23 -O2 -I"$LAB/tools/lab-nn/include" \
  evaluation-attention-formal-20261228/verify.cpp \
  "$LAB/tools/lab-nn/src/reasoning/formal_engine.cpp" -o /tmp/verify-attention-formal
python -B evaluation-attention-formal-20261228/build.py \
  --lab "$LAB" --engine /tmp/verify-attention-formal
python -B -m unittest discover -s evaluation-attention-formal-20261228
```
