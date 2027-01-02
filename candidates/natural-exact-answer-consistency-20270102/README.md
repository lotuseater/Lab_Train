# Natural exact-answer consistency practice

Newly authored **candidate** for the general-language math/probability
replay stream, not a change to the running 9B+ recipe.
The intermediate frozen-glue 9B+ showed contradictory arithmetic,
repetitions and incorrect natural open answers even where the underlying
formal reasoning was promising. These exercises teach one useful pattern:
start with the exact answer and give a short, internally consistent
derivation. This is not a universal instruction for assistant replies.

Six ordinary mathematical families: pooled means, repeated inventory changes
(including exact integers above 2^31 and 2^24), proportional material use,
exactly-one independent events, exactly-two marked tokens without
replacement, and conditioned ordered number pairs. All answers are integers
or reduced rational numbers, without floating-point approximation.

| Partition | Distinct numeric worlds | EN | UK | Total |
|---|---:|---:|---:|---:|
| Train | 384 | 384 | 384 | 768 |
| Dev | 96 | 96 | 96 | 192 |

Each family has 64/16 worlds. Translations stay in the same group. No
canonical parameter world repeats across the split (swapping group means,
rescaling equivalent proportions, or swapping/reducing independent event
probabilities is also checked). Dev prompts use a separate third wording
scheme in each language, absent from train. They are new numeric and
wording combinations, not unseen mathematical structures.

**CPU verification.** The C++23 builder and independent verifier compiled
with GCC 14.2 (-O2 -Wall -Wextra -Werror). The verifier recomputes means,
ledger and ratio operations by iteration and probabilities by enumerating
finite cases. All 480 world labels, 960 numerical prompt/result/trace
records, group/language/split checks passed. Changing a final answer,
intermediate numeric trace or split was refused. Rebuild byte-identical.
The 960 prompts have zero exact normalized matches and zero shared
13-word runs against the frozen 48-query V1/V2 answer panel. This lexical
screen is not a general semantic nonoverlap certificate against all
historical banks; no frozen query or its specific solution was used.

Only `data/train.jsonl.gz` is eligible for supervised replay. It follows
the existing six-field grouped replay schema. `dev` and `key` must never
enter train. The candidate is deliberately small; use existing broad
language, code and general assistant data alongside it. Before registration,
check all current eval exclusions and real Qwen tokenizer/loader limits,
then compare same-parent whole-network training and independent dev
responses. Neither model accuracy nor training benefit is proven yet.

## Reproduce

From this directory on a full authorized checkout:

```sh
g++ -std=c++23 -O2 -Wall -Wextra -Werror \
  -I/path/to/probabilistic-learning-lab/tools/lab-native/include build.cpp -o /tmp/nat-build
g++ -std=c++23 -O2 -Wall -Wextra -Werror \
  -I/path/to/probabilistic-learning-lab/tools/lab-native/include verify.cpp -o /tmp/nat-verify
/tmp/nat-build /tmp/new-nat-rows
/tmp/nat-verify /tmp/new-nat-rows
# Use the final 1024-cap or original pinned prompt file from the Lab repository.
python verify_overlap.py /tmp/new-nat-rows "$PANEL"
/tmp/nat-build /tmp/new-nat-rerun
diff -qr /tmp/new-nat-rows /tmp/new-nat-rerun
python pack.py /tmp/new-nat-rows /tmp/new-nat-pack "$PANEL"
```

Manifest pins the exact compressed/uncompressed outputs; the provided
manifest was built with the cap-1024 panel, which contains the same prompt
texts as the original.
