# Bilingual CE pilot for 9B before 27B · 28 December 2026

Candidate for BOARD 7266. The frozen selection index pins each row's source, original group, stratum and token budget. The builder materializes a separate replay pack with intact prompts and responses. Historical routes keep their existing inputs. [Learning Lab board](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

## Loader census

| Context cap | Historical `topics21` ID-eligible rows with complete prompt and answer | Candidate with complete prompt and answer |
| ---: | ---: | ---: |
| 160 | 46,167 / 89,508 | 6,642 / 18,913 |
| 384 | 77,004 / 89,508 | 16,192 / 18,913 |
| 512 | 83,670 / 89,508 | 18,913 / 18,913 |

`topics21` already supplies general language, concise answers, recall, elementary symbolic and applied reasoning, arithmetic and units. Its fixed export has 96,507 rows. The pinned driver exclusions leave 89,508 before layout qualification. At 160, the 2,150,720 reader label tokens include rows with incomplete prompts or answers. The candidate uses 512, with a 256-token answer cap as in Stage C. Token counts split NFC-normalized prompt and newline-plus-response into two sequences. Complete premise means every prompt token survives. Counts of supervised tokens are CE label positions before model sampling. The native check exercises the pinned C++ tokenizer, text reader and formal glue layout on the selected rows, with no weights loaded. An attachment with its own statement limit needs to honor the native statement-count histogram. [Census](CENSUS.json) · [Native audit](NATIVE-CHECK.json)

## Candidate sources and grouping

| Stratum | Route | Groups | Rows | Supervised tokens, each row once |
| --- | --- | ---: | ---: | ---: |
| Ordinary language and recall | Existing `topics21` subset | 1,200 | 3,678 | 48,315 |
| Applied arithmetic and units | Existing `topics21` subset | 1,200 | 1,855 | 62,643 |
| Short logic and probability | Existing `topics21` subset | 1,200 | 3,916 | 199,614 |
| Worked signed proofs | Opt-in | 288 | 3,456 | 147,694 |
| Worked essential conjunctions | Opt-in | 144 | 864 | 59,166 |
| Conditional probability and percent | Opt-in | 128 | 512 | 26,700 |
| Graph and signed-binding traces | Opt-in | 48 | 3,072 | 237,696 |
| Transfer count and event traces | Opt-in | 96 | 1,536 | 62,032 |
| Open prose | Opt-in | 12 | 24 | 1,619 |
| **Total** | | **4,316** | **18,913** | **845,479** |

The opt-ins are new inputs for Native. They do not reach the pinned `topics21` route merely because the data exist in Lab_Train. The paired transfer-perspectives bank from #241 retains its dedicated same-update contract and is outside this mix. The 12 newly authored open-language situations have one acceptable prose answer per language under CC0 1.0. They are a small CE seed with an author review. Source licenses and attribution for every inherited row follow its original bank. [Source pins](INPUTS.json) · [Exact selection](selection.jsonl.gz)

Group eligibility and SHA-ranked selection precede sampling. Both translations, if published under one original group or supported language suffixes, share a group. For the three historical strata, group selection reserves up to half the quota for recognized bilingual groups, then takes equal monolingual group quotas where available. Label-token shares from materializing each row once differ from the expected shares under uniform group-then-member draws. Use the latter for replay planning and the actual receipt for all trained comparisons. Historical release groups are proxies for worlds. Some older templates or translations lack a shared identity in the source.

The exclusion audit quarantines whole source groups with a held ID, held group, normalized exact text or near text. It applies the registered `topics21` exclusion inputs and also checks LF1, LFX, the follow-up prose probes, #235 and the named held banks. Near text means three shared distinctive 13-word windows or a Jaccard score of at least 0.5 over 5-word windows using distinctive intersections. A window is distinctive when it occurs in up to eight protected texts. Common template text alone therefore has limited influence. This audit cannot certify arbitrary paraphrases or cross-language equivalence with missing family identity. The manifest records exactly which held files were screened. No held content is distributed here.

## Dose and promotion

Under uniform group-first draws, the expected CE stream averages 27.76 supervised tokens per draw and 53.5% Ukrainian supervised tokens. The full export contains 493,822 Ukrainian and 351,657 English label positions. At 16,000 replacement draws expect about 4,210 distinct released groups. At 32,000 draws about 3,719 groups are expected to be seen at least five times. This pilot will repeat heavily at the longest dose. Graph binding supplies 3,072 rows in 48 complete groups after the 512-token filter. A longer-text or wider-world claim needs additional complete graph families and substantially more independently authored open prose.

First qualify an inexpensive CE-only 9B screen on the same parent and freeze a 100-update cost receipt. Compare 500/1,000/2,000 on the same schedule when capacity allows. At each anchor compare matched supervised-token totals and context budget. Cross a repeated subset with new whole groups and record family, language, prompt survival, drawn unique groups, row repeats and the actual token counts. This separates repetition from new material. Keep open-language, long free-answer, multi-step and retention outcomes on independent worlds. LF1, LFX, #235 and the other protected panels stay outside CE and checkpoint selection. Confirmation uses independently authored worlds and groups translations for uncertainty. Existing 500-update results and tiny dose screens do not establish the needed 27B token total. [Historical dose audit](https://github.com/lotuseater/probabilistic-learning-lab/tree/main/results/optimizer-dose-1228)

## Reproduce

Use Python 3.11+ and `tokenizers==0.22.1`, with the Qwen3.5-9B tokenizer from the earlier census and the path/digest pairs in `INPUTS.json`. Public paths resolve from the Lab_Train root. Link the external filenames to these unchanged files before building.

- The historical `topics21-train.jsonl.gz` and `topics21-near.jsonl` are `train.jsonl.gz` and `replay-21topic-near-compares-v2.jsonl` under [the topics21 release](../../replay-21topic-20261225).
- The six general text and eval fixture names point to the corresponding files under `tools/lab-nn/tests/fixtures/` at [77ada5e5](https://github.com/lotuseater/probabilistic-learning-lab/tree/77ada5e54f3bd9e3e994fd2bb999e4a9e499948e/tools/lab-nn/tests/fixtures).
- Resolve `lf1.jsonl` to `results/gluetrain-longform-1228/prompts.jsonl`. Resolve `lfx.jsonl` to `results/data-longform-1228/panel/prompts.jsonl`, and `lfx-prose.jsonl` and `lfx-prose-distractor.jsonl` to `results/data-longform-prose-1228/panel/prompts.jsonl` and `distractor-input.jsonl`. The builder checks their exact SHA-256 values. [Private Lab repository](https://github.com/lotuseater/probabilistic-learning-lab)

```sh
python3 -B -m unittest -v
python3 -B build.py --external "$INPUTS" --tokenizer "$TOKENIZER" --out /tmp/ce-pilot
cmp CENSUS.json /tmp/ce-pilot/CENSUS.json
cmp selection.jsonl.gz /tmp/ce-pilot/selection.jsonl.gz
python3 -B native_probe.py --lab "$PINNED_LAB_CHECKOUT" --json-include "$JSON_INCLUDE" \
  --tokenizer "$TOKENIZER" --historical "$INPUTS/topics21-train.jsonl.gz" \
  --train /tmp/ce-pilot/train.jsonl.gz --out /tmp/ce-native
python3 -B audit_native.py --candidate /tmp/ce-pilot --external "$INPUTS" \
  --native-historical /tmp/ce-native/historical.tsv --native-selection /tmp/ce-native/selection.tsv \
  | cmp - NATIVE-CHECK.json
```

The native receipt was produced with GCC 14.2 in C++23 mode, PCRE2 10.46 and nlohmann/json 3.11.3. It wraps the source at the pinned revision without linking LibTorch. Native training claims, actual replay exposure, GPU fit and model quality are pending separate qualification.
