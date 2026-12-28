# Ledger text family for frozen-host arity comparisons

One versioned training text stream and one separately scored held panel for COMBINED-V1 §13a 3d and BOARD 7817. The six sources are the original train/held splits of #259, #261, #263, #266, #267 and #268. Their text and answer targets are copied verbatim. Public development derivatives, cross-checks, long histories, held keys and LF1 remain outside the training export.

| Source | CE rows | CE worlds | Held rows | Held worlds |
| --- | ---: | ---: | ---: | ---: |
| Alias and payment evidence | 1,920 | 48 | 960 | 24 |
| Payment slot and alias selection | 2,304 | 24 | 1,152 | 12 |
| Ledger revisions at a cutoff | 864 | 36 | 432 | 18 |
| Shared cutoff between publications | 2,592 | 24 | 1,296 | 12 |
| Probability under an uncertain shared cutoff | 576 | 24 | 288 | 12 |
| Scope reinstatement | 576 | 24 | 288 | 12 |
| **Total** | **8,832** | **180** | **4,416** | **90** |

## Runtime contract

Use `data/train.jsonl.gz` as the Stage C replay text stream. The native default text field uses `prompt` + LF + `response`. Source IDs, bilingual world groups, topics and languages are retained. Stable hash order intersperses source rows. To read this full file with the native reader, use `--replay-tokens 512 --replay-max 8832 --replay-stride 1` or equivalent catalog settings. This pack contains 172,538 supervised token positions before sampling. All rows retain their full text under 512 with the pinned native tokenizer and reader. At the existing ordinary-stream setting of 384, 2,112 Ukrainian rows lose context, so that setting does not read this pack intact. Use the same stream, caps and selection across compared arms. Keep existing registered banks and the ordinary-language retention panel separate.

Give a generator only `data/held-input.jsonl.gz`. The pinned no-thinking Qwen chat wrapper with 64 output tokens reserved reaches 569 tokens. Use a full-context envelope of 576 or more for that wrapper. At 512, 1,056 Ukrainian rows exceed the combined envelope. The raw replay and held chat budgets are separate. Report actual termination/truncation evidence for the runner in use.

Pass one JSONL object per inference with `id` and raw `answer`. The evaluator dispatches to the existing source scorers and joins complete worlds across arms. Missing answers count as failures. Report rows and complete worlds by source alongside the paired gains/losses. These sources include both one-record and multiple-record controls. They do not imply that every row requires a pair read.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/ledger-text-family
diff -qr data /tmp/ledger-text-family
python -B qualify.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" --lab "$LAB" --json-include "$JSON_INCLUDE" | cmp - QUALIFICATION.json
python -B score.py --predictions candidate.jsonl --baseline pair-read.jsonl
```

Use the pinned [#242 native audit source](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) and [#261 chat template](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). The manifest records source and output pins, row and world counts and CC0-1.0 licensing. The aggregate audit finds no held/train collision under the named ID, group and lexical checks. Three tests exercise byte reproduction, prompt/key separation and synthetic scoring of all six scorers. No model runs or scheduler changes.
