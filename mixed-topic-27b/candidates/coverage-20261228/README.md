# Bilingual prose and graph coverage · 28 December 2026

Opt-in extension for BOARD 7296 and 7298. The release expands the #242 CE pilot and freezes separate held panels to evaluate free answers. [Learning Lab board](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

| New bank | English + Ukrainian prompt rows | Worlds | Primary use |
| --- | ---: | ---: | --- |
| Graph train | 4,608 | 144 | CE with worked signed rules |
| Graph held | 1,920 | 60 | Exact verdicts and paired operand changes |
| Prose train | 48 | 24 | CE with original free-text answers |
| Prose held | 120 | 60 | Human-adjudicated free generation |

## Graph controls

A world has two directed acyclic lanes of short rules. Each lane forks into independently derived arms that must meet before its exit. The 16 logical cells cross the observed start, observed supporting fact, placement of a second operand and signed exit. The operand placement changes entailment while holding the first-antecedent graph fixed. English and Ukrainian versions share the same world. Training uses unary and binary rules. Held uses new setting and sentence constructions and includes a ternary conjunction in each lane. Distinct ordered dependency structures are generated before any surface variants. The three training and two held settings each contain many such structures. The labels are 25% true, 25% false and 50% genuinely unknown, with decisive proof depths 3–7.

A CNF solver and forward chaining agree on all 6,528 labels. The audit reparses both languages, checks the fixed first-antecedent graph, then confirms that every binding pair changes entailment. In all 7,488 decisive arm-removal checks, removing a required arm changes the verdict to unknown. Ignoring every condition beyond the first gives 960/1,920 held verdicts and 0/60 complete worlds. A solver that only sees the observed facts, even with world and language identities, has the same row ceiling. The supplied scorer reports first-line verdicts and complete binding pairs. The worked training targets contain ordered evidence steps. Evaluation of generated explanations needs separate semantic review. Raw held prompt maxima are 378 Qwen tokens for graph and 101 for prose, before the chat template and generation budget. [Data manifest](data/MANIFEST.json)

## Prose retention

The 24 training worlds cover reflective writing, feedback and interpretation. The 60 held worlds span six separately authored task types with ten situations each. Each language version has the same three semantic criteria and accepts varied wording. Give the model the prompt only. Collect matched free generations without forced short-format parsing. Give blinded reviewers the prompt, output and language-specific criteria. Each adjudicated ID takes three Boolean criterion results and a Boolean `critical_error` for a material contradiction, invented premise or failure to follow the task. The scorer counts a world only when both languages meet every criterion with no critical error.

Treat the world as the paired unit for comparisons between checkpoints. Keep the English and Ukrainian results visible, report incomplete output and reviewer disagreement, and resolve disagreements before comparing arms. If zero of 60 independent representative worlds are harmed, the one-sided 95% binomial upper bound would be 4.87%. These worlds are authored and stratified. Their representativeness and reviewer agreement are unmeasured. [Held scoring keys](data/prose-held-key.jsonl.gz)

## CE overlay and exclusions

The qualified overlay adds 144 complete graph worlds and 24 prose worlds to the opt-in #242 pool. This brings the graph pool from 48 to 192 groups, and the open-prose pool from 12 to 36. Every row of the extension retains its full prompt and answer at 512 tokens and passes the pinned C++ formal glue layout. Selection metadata includes language for each row. The original #242 and #243 files, #241's same-update diagnostic, and registered data routes remain pinned. [Admission and digests](ADMISSION.json) · [Language-tagged selection](addon-selection.jsonl.gz)

The overlay screens whole training groups against the #242 protected inputs, including LF1/LFX, #235 and the historical held banks, as well as the new held banks. It uses the exact ID/group, normalized text and distinctive-window guard from #242. No addon group was excluded. The frozen #242 candidate was also checked against the new held banks and no group needed removal. This covers the pinned inputs and the checked surface criteria. Arbitrary paraphrases and semantic equivalents across languages remain outside the guarantee. Do not mix the new held prompts or keys into CE or checkpoint selection.

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/coverage-data
diff -qr data /tmp/coverage-data
python3 -B qualify.py --external "$INPUTS" --tokenizer "$TOKENIZER" \
  --base "$CE_242_TRAIN" --lab "$PINNED_LAB_CHECKOUT" --json-include "$JSON_INCLUDE" \
  --out /tmp/coverage-overlay
cmp ADMISSION.json /tmp/coverage-overlay/ADMISSION.json
cmp addon-selection.jsonl.gz /tmp/coverage-overlay/addon-selection.jsonl.gz
python3 -B score.py --keys data/graph-held-key.jsonl.gz --outputs graph-outputs.jsonl
python3 -B score.py --prose --keys data/prose-held-key.jsonl.gz --outputs prose-adjudicated.jsonl
```

Use the same tokenizer, pinned Lab source, C++ dependencies and external inputs as in [the #242 recipe](../ce-pilot-20261228/README.md). The materialized combined pack in `/tmp/coverage-overlay/train.jsonl.gz` is for a separate CE pilot. No model, queue or GPU activity was needed for this qualification. Original data are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) and inherited rows retain their source terms.
