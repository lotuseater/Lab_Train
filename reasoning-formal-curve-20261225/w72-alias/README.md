# w72 with explicit person co-reference

This bank implements BOARD 9198 for the formal-v1 graph arm. It keeps all
**20,000 w72 training worlds** in order, including statements, questions,
formal answers and seeds. A canonical name introduces a second name with
a parenthesis such as “Ann (called Nan)” or a role such as “Ann (the baker)”.
Later selected statements refer to the same person by that alias. The
first name remains visible, and every question keeps its original phrasing.

The denominator for the nominal one-third dose is **statements with a
person name**. Only a later mention after a usable introduction can be
edited. Even if every repeated mention were replaced, the ceiling over all
logic statements would be 10,268/56,871 or 18.1%, because the other
statements are general rules or first mentions. The measured dose is:

| Subject | All statements | With a named person | Replaced | Replaced / all |
|---|---:|---:|---:|---:|
| Logic | 56,871 | 23,602 | 7,867 | 13.8% |
| Counts | 46,829 | 46,829 | 15,610 | 33.3% |

The generator replaces at most one person mention per selected statement.
Over 3,117 count worlds have aliases for both people. The selected logic
worlds have at most one aliased person per world. Each alias is unique in
its row. Names and definite role descriptions are both used. A first
mention with a possessive suffix is held out of alias selection to keep
the introduction grammatical. Chance rows keep the original text.

Each treatment row has one extra field, alias, an array of
[visible mention text, zero-based statement index, canonical name].
It lists the later replacements. The introduction appears in the text at
the earlier original mention. Graph gold bindings may consume alias
metadata offline. Give text-only evaluation only the prompt.

### Artifacts

- train-control.jsonl.gz is byte-identical to w72 train.jsonl.gz.
- dev, words, long, held_all, digits and other are copied byte for byte
  from w72.
- alias-held and alias-held-control are a separate comparison on the
  513 logic and count worlds selected from held_all. The two files share
  the same formal worlds and held wording. Only the former adds a separately
  named alias or role at one or two later mentions. Training and held alias
  lists are disjoint. Held formal records have zero exact overlap with
  training. This comparison measures aliases and their introduction
  together, with no equal-token-length control.

The reverse reader reconstructs the original text from every treatment
row using the visible introductions, statement indices and alias targets.
It checks that every replacement resolves to an earlier unique anchor.
The pinned exact C++23 engine at Lab 8407f099 verifies the answer and
prompt grounding on all 20,513 treatment rows. Three tests cover exact
rebuild, full reversal and unchanged control and evaluation hashes.
The Qwen3.5-9B raw prompt-plus-answer maximum is 198 tokens for both
training arms, without chat or special tokens. The manifest records
source and output hashes and the interventions by subject.
[Manifest](WORDINGS.json) · [Context census](CONTEXT.json)

```sh
python -B reasoning-formal-curve-20261225/w72-alias/build.py --out /tmp/w72-alias-rebuilt
python -B -m unittest discover -s reasoning-formal-curve-20261225/w72-alias
```

This increment qualifies the data and immutable comparisons. Learned versus
gold binding and model transfer remain to be measured.
