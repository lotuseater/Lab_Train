# Exact large integers, held v2

Separate held-only bilingual diagnostic for BOARD 13189. #427 v1 stays frozen as the adjacent-value screen. This directory adds no training data, evaluator registration or inference.

There are 7,168 prompts in 128 independent clusters. In each cluster, one large anchor and two alternatives share their last four magnitude digits and decimal width. The alternatives are equally far from the anchor on opposite sides. One pair aliases in FP32, and the other crosses a rounding boundary. No source magnitude is reused across clusters. The four magnitude bands begin at 2^40, 2^44, 2^49 and 2^53. Each band has eight clusters in each of four gap buckets, with distance approximately 4–8%, 10–18%, 22–34% or 48–74% of the local FP32 ULP, quantized to 10,000. The realized panel has 96 distinct gaps from 10,000 to 762,170,000. High prefixes vary across clusters and bands. The experiment isolates distinctions within a rounding neighborhood and leaves arbitrary distant operands to other benchmarks.

Each pair supports both comparison directions, an equal-value control, signed addition and subtraction, and a missing-second-value control per operation. Every missing value has a decided counterpart with the same first cell and question. Both languages and both alias strata are represented in every cluster. Integer results include positive and negative cancellation gaps, large positive and negative sums, and comparison signs. The FP32 tag describes the source pair, including for the equal and missing variants. For an alias-effect readout, compare matched decisive variants and report equal/missing controls separately.

## Run and score

Send only the `prompt` text from `data/held-input.jsonl` to the model and retain its opaque ID outside the prompt. The separate key has exact decimal answers and cluster metadata. It is a public held asset, so it is not a private blind test. Store model predictions with `id` and a string `answer` and run `python -B score.py predictions.jsonl`. The scorer accepts a canonical signed decimal integer or `unknown` and reports exact scores, output-format validity, and complete clusters. Report decided and unknown accuracy separately, plus exact and complete-cluster accuracy by operation and language. Use the 128 clusters for paired uncertainty estimates. This diagnostic can support a future controlled specialist-state intervention. The panel alone does not attribute correct answers to a model component.

The independent C++23 oracle parses the bilingual prompt, recomputes each answer with exact bounded signed integer arithmetic, and checks the FP32 relation using IEEE binary32. It agreed on all rows and found 708 distinct answers. Prompt-only baselines scored:

| Baseline | Correct out of 7,168 | Complete clusters out of 128 |
| --- | ---: | ---: |
| Centered last digit (BOARD 13189 method) | 2,048 | 0 |
| Signed last four digits | 2,048 | 0 |
| Decimal string order, copy first literal for arithmetic | 3,072 | 0 |
| FP32 operands and arithmetic | 2,560 | 0 |

The string comparator solves decided comparisons by comparing lengths and lexicographic order without calculating arithmetic. All baselines can detect the explicit missing-value marker. Their scores quantify the tested shortcuts only.

The overlap audit checked 133,787 rows of pinned W72, topics21, #210 and #212 training inputs plus all 640 #427 inputs. No case-folded normalized prompt, number-masked prompt or large operand magnitude matched. Audit every additional bank or replay actually used by a future checkpoint before claiming full separation.

The public Qwen3.5-2B tokenizer at `15852e8c16360a2fea060d615a32b45270f8a8fc` and Qwen3.5-9B tokenizer at `c202236235762e1c871ad0ccb60c8ee5ba337b9a` have identical SHA-256 and exact token IDs here. Both round-trip 7,168/7,168 byte for byte, with zero token-ID collisions. English prompts are 54–87 tokens and Ukrainian 77–118. The longest newline plus answer is 19 tokens. BOARD 13166 lists the different deployed `fe000e3e` tokenizer digest; its slot-specific measurements remain pending.

## Reproduction

Set `json_include` to a directory containing nlohmann/json.hpp and use the pinned public tokenizer files. Use `tokenizers==0.22.1` for the tokenizer audit.

```sh
out=$(mktemp -d)
python -B build.py --out "$out"
diff -qr "$out" data
g++ -std=c++23 -O2 -Wall -Wextra -Werror -fsanitize=undefined -I"$json_include" oracle.cpp -o /tmp/exact-int-v2-oracle
/tmp/exact-int-v2-oracle data/held-input.jsonl data/held-key.jsonl | cmp - ORACLE.json
python -B audit.py | cmp - AUDIT.json
python -B tokenizer_audit.py "$tokenizer_2b" "$tokenizer_9b" | cmp - TOKENIZER.json
```

CC0-1.0 original synthetic material. The manifest pins the two data files independently.
