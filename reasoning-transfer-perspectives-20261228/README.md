# Bilingual transfer perspectives · 28 December 2026

BOARD 7230 audited 837 single reversals from 384 archived K1 stories. Of 696 edits with both final balances nonnegative, 107 had an impossible intermediate step. This release supplies fresh civilian ledgers for the paired text pilot in BOARD 7226. [Learning Lab board](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

| Split | Independent worlds | Prompt rows |
| --- | ---: | ---: |
| Train, paired | 162 | 2,592 |
| Public held, paired | 81 | 1,296 |
| Public held, untouched | 18 | 72 |
| Public held, zero eligible | 18 | 72 |

Each paired world has four accounts, one kind of stock, and six, eight or ten transfers. One edit reverses a focal transfer. A second independently reverses a transfer between the two other accounts. Both queries name an endpoint of the focal transfer. These three choices yield eight cells per language. For each queried account, all four histories have the same word, number and punctuation multisets. Reversing the focal transfer flips its signed contribution and changes the queried final balance. Reversing the unrelated transfer preserves both target values. The other queried account has the opposite sign. English and Ukrainian translations share one independent world. Length and early/middle/late focal position are stratified. Train and held use different everyday settings and sentence constructions. [Manifest](data/MANIFEST.json)

The builder checks all four histories for nonnegative balances before rendering. The independent verifier parses the exported text, computes each account's cumulative signed sum, checks every prefix and reconstructs the matched edits and answers. All 279 worlds have distinct canonical ordered ledger signatures even after account renaming and dropping arrow directions. The untouched controls have legal alternatives but expose only the original. Every attempted single reversal is prefix-illegal on the zero-eligible originals. The generator logged 37,698 final-legal, prefix-illegal single reversals across the two candidate pools. These are counts from quota-stopped generation. [Text audit](TEXT-AUDIT.json)

On the paired held panel, always predicting a gain achieves at most 648/1,296 joint rows and 0/81 complete worlds, even with the other fields supplied. Always choosing the focal sender has the same ceilings. Using the correct signed focal change as the only update to opening stock gets 96/1,296 joint rows and 1/81 worlds. The audit breaks these numbers down by language, length and control.

## Train and score

Each line of `data/train-groups.jsonl.gz` gives one world's 16 training IDs. Keep them within the same optimizer update, including when gradient accumulation is used. If combining several worlds per update, use equal world weights. Use the same rows and update/token budget in any separation comparison. An exact schedule and training recipe belong to that comparison. The release supplies the indivisible data groups. Treat a full world as the unit of summary, with matched pair and per-field results available as diagnostics.

Pass only the `prompt` to the model. The scorer consumes JSONL with an `id` and an `answer` string of three lines containing requested account code, signed change and final stock. It reports the three fields separately and jointly, both sides of each contrast and all cells/languages in a world. Report untouched and zero-eligible controls separately. Keep held prompts and keys out of CE and checkpoint selection.

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/transfer-perspectives-rebuilt
diff -qr data /tmp/transfer-perspectives-rebuilt
python3 -B verify.py | cmp - TEXT-AUDIT.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
python3 -B score.py --key data/held-control-key.jsonl.gz --predictions control-predictions.jsonl
```

Zero normalized exact prompt matches across 206,376 named prior rows, counting the named exports individually. Raw Qwen tokenizer maxima are 304 tokens for train prompt plus response, 308 for paired held prompts and 302 for controls. Add the template and generation allowance when setting context. This is a controlled four-account, one-item arithmetic probe. Its templates cover a small range of ordinary language and it gives no trained-model result or training-volume estimate. The [#240 item-binding baseline](https://github.com/lotuseater/Lab_Train/pull/240) can be scored independently. Original synthetic material under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Overlap](OVERLAP.json) · [Tokenizer census](TOKENIZER.json)
