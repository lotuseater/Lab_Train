# Shared surface and distinct people

This held companion to w72-alias implements BOARD 9304. All **513**
held source worlds contribute one four-arm contrast, for **2,052**
English prompts. The original formal facts are kept as background.
Each contrast adds the same late factual probe and a common question.
The effect of rebinding the probe is deliberately observable. A logic
query asks about a fresh attribute, and a counting query asks about
the original person after one additional finding event. This design
tests the identity of the added mention. It does not expect the
original held answer to stay the same after adding the probe.

| Arm | What the focal mention means |
|---|---|
| same_name_alias | The local nickname maps to the person named in the question. |
| distinct_person | The exact same nickname maps to the other roster person after swapping the nicknames. |
| qualified_role | The early or late shift qualifier picks exactly one of two people with the same role noun. |
| unresolved_role | Either of the two people may be the subject, and the records give different answers. |

In the name pair, the question, probe noun phrase, facts, and word and
punctuation multiset are fixed. The answer changes in **513/513** pairs.
A deterministic shortcut that uses the name surface alone and ignores the
roster has a ceiling of **0/513** complete name pairs and **513/1,026**
answer rows. Within each four-arm contrast, all prompts are equal-length
under the pinned Qwen3.5-9B tokenizer and thinking-disabled chat wrapper.
Every row fits 512 tokens with 64 reserved, with a maximum of 367.
[Context census](CONTEXT.json)

The alias arm has 129 true and 129 false logic answers. Under the
distinct-person arm all 258 logic answers are unknown. Both counting
answers are distinct integers. In the unresolved role arm all 513 answers
are unknown. Each such row records two explicitly checked completions.
For logic, one binding entails the signed attribute, while the other leaves
it unknown. For counting, the two bindings yield different integers.
Unknown in this arm means that the available facts do not establish a
single answer.

Send only held-input to the model. The held key records mention_entity for
the **focal probe subject only**. Its zero-based UTF-8 byte span is
end-exclusive, its entity ID is local to the world, and null denotes an
unresolved mention. The candidate IDs and possible formal records are
offline gold. The two roster entities are named in the key so a scorer can
join predictions to canonical IDs. Evaluate binding and final answer
separately, report name-pair and four-arm completeness, and count each
source world once. The separate Values checker can consume this schema.

The exact C++23 engine at Lab 8407f099 validated answers and grounding for
all 2,565 formal completions. The tests independently parse the roster and
qualifier, verify all focal spans and matched controls, and reproduce the
same bytes. This intentionally reuses the prior held worlds for comparison.
Keep these contrasts out of training. Model results are pending.
[Manifest](data/MANIFEST.json)

```sh
python -B reasoning-formal-curve-20261225/w72-identity-twins/build.py \
  --tokenizer /path/to/pinned/tokenizer.json --out /tmp/identity-twins
W72_IDENTITY_TOKENIZER=/path/to/pinned/tokenizer.json \
  python -B -m unittest discover -s reasoning-formal-curve-20261225/w72-identity-twins
python -B reasoning-formal-curve-20261225/w72-identity-twins/context.py \
  --tokenizer /path/to/pinned/tokenizer.json --template /path/to/pinned/chat-template.jinja
```

[Stage B2 export](b2/README.md) folds roster context into the first mention
and supplies native sentence offsets and focal pointer targets for all arms.
