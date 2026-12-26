# Civil bilingual signed-integer edge cases — source binding and accidental invariance

Independent candidate following board 4368/4402/4445. Abstract integer exercises on fictional paper cards in peaceful mathematics, art, library, and classroom activities. No real persons, operational decisions, force or targeting. Complements #204/#207/#209: those dev traces contain no equal operands, zero operands or zero results. This is a **new** separate corpus, not an alteration to the original test, nor an active training admission.

## Data model

Each context has two labeled calculation cards with local P and Q, each containing one of 12 cases:
equal positive, equal negative, both zero, zero left, zero right, opposite positive first, opposite negative first, unequal positive, unequal negative, undefined left with zero, undefined right with nonzero, both undefined. In each story, card A cycles over these cases; B uses a cyclic offset of 1 or 5 with different positive magnitudes. Cross both target cards, all three operations (+, -, *), and both operand orientations (P first or Q first). For each row, return first operand in the **requested expression**, second operand, scalar result. The question selects one card explicitly, rejecting the other. A skipped/undefined variable is not zero; under the stipulated exercise convention any expression with an undefined operand is undefined, even with a zero second operand. No implicit definitions carried between cards. Answers use exactly three integer or '?' tokens (no prose). Inputs are the prompt only, not metadata or answer.

| Split | Story groups | Form families | Rows (UK + EN) |
|---|---:|---:|---:|
| train | 6 | 2 | 3456 |
| dev | 3 | 2 | 1728 |
| test | 3 | 2 | 1728 |

12 bilingual authored contexts, 24 distinct fictional card titles, six paired form families, 48 distinct nonzero magnitudes partitioned by story/split, deliberately with a larger held magnitude range (not a matched-distribution claim). Groups, card labels, form families and magnitudes disjoint across splits; basic arithmetic schema and rule intentionally shared. Correlated rows: 576 per story including both languages; not 6912 independent observations. Each language has half the rows. Active/passive constructions, differing assignment order and card order, negative source instructions, and localized unassigned wording. Self-reviewed wording, not independent human linguistic review.

Independent finite parser extracts the actual card title, assignments, target and expression from text and calculates result via repeated addition for multiplication and additive inverse for subtraction. It shares the finite form inventory, not the generated labels or source operand metadata. All 6912 records checked against inverse; 432 elementary oracle comparisons (3 operations x 12 x 12 operands in [-5,5] or undefined); same exact IDs and deterministic gzip. For each of the 3456 orientation pairs and 3456 target pairs, lexical token multiset (word/punctuation regex, not model tokenizer) and UTF-8 length exactly match. Foil-only shift on card A retains correct answers. All group, source, form and magnitude partitions tested.

## Audit and scoring

    python build.py
    python -m unittest -v test_build
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python diagnostics.py > diagnostics.json
    python score.py predictions.jsonl --split dev

Predictions JSONL must contain exactly id and answer, complete split IDs. Match each operand and result separately, selection/joint correctness, validity, own arithmetic consistency and result correctness conditional on wrong/invalid selection. Report numeric-type confusion (zero/nonzero/undefined/invalid) per field, exact numerical correctness, per-language, operator, case, group macro and three-field transition matrices. Projection of a predicted output's change mask is not evidence of correct values. For each edge report expected vs observed mask, endpoint correctness, joint endpoint+expected-delta, invalid coverage, spillover and missed observed changes. Invalid is not interpreted as unchanged. Score every unordered edge once, including orientation, target, shift, cross-language, and all three operation pairs. Shift with target A changes only the unselected card (foil), with target B changes selected card. Explicitly stratify orientation changes into same defined equal values, same undefined pair, changed commutative invariance, changed undefined invariance, changed noncommutative result, other accidental invariance if present. For operation switches, split coincident scalar into undefined, zero, nonzero. No causal/latent model faithfulness claims, and no IID confidence intervals.

Prior overlap: 105 SHA-pinned earlier civil JSONL/gzip files at Lab_Train 749a792c0a08c70c55c666d6537f4a814322fb85, 83,976 prior prompts, 0 exact normalized matches; all 6912 normalized new prompts distinct. All 24 contexts and predeclared 96 full-prompt sample (cases 0,2,5,9, shift 1, subtraction, card A, P first, all groups/languages) word-five Jaccard max 0 and .014286 respectively, none >= .25. Lexical check only; no proof of semantic independence or overlap outside audited civil paths.

## Actual local controls

11 local tests passed, all 6912 finite text inverse checks. Test split has 1728 rows (3 underlying groups), including 432 equal-defined operand pairs (including both zero), 288 nonzero opposite pairs, 576 with at least one zero, 432 with undefined operands, 432 zero and 432 undefined scalar results. Overlapping bins are intentional. Of 864 orientation pairs, 216 equal-defined same selections, 72 both undefined same selections, 288 changed commutative invariant result, 144 changed undefined invariant result, 144 changed noncommutative result. Thus only 144/864 have changed scalar. Of 1728 operation-switch pairs, 624 have coincident scalar (432 undefined, 144 zero, 48 defined nonzero). These are exact counts of the finite bank.

| Synthetic control | Selection /1728 | Scalar /1728 | Joint /1728 | Own consistency /1728 |
|---|---:|---:|---:|---:|
| Gold | 1728 | 1728 | 1728 | 1728 |
| Reverse slots, recompute | 576 | 1440 | 576 | 1728 |
| Reverse slots, gold scalar | 576 | 1728 | 576 | 1440 |
| Invalid slots, gold scalar | 0 | 1728 | 0 | 0 |
| Always P then Q | 1152 | 1584 | 1152 | 1728 |
| Use wrong card | 0 | 264 | 0 | 1728 |
| Missing as zero | 1296 | 1296 | 1296 | 1728 |
| Zero as missing | 1152 | 1296 | 1152 | 1728 |
| Always add | 1728 | 1008 | 1008 | 1008 |
| Constant zero | 144 | 432 | 144 | 1728 |
| Train-only word unigram NB | 144 | 444 | 144 | 1716 |

Reverse-and-recompute: 864/864 orientation change masks correct, only 288/864 joint endpoints correct; both endpoints correct on none of the 576 selection-changing orientation pairs. Reverse with gold scalar still has 1152 wrong selections despite perfect scalar score. Always-P-then-Q both-endpoint score 288/864, wrong-card 0/864 with correct scalar in 264/1728 rows. Missing-as-zero predicts zero for 336/432 truly undefined results, nonzero for 96/432. Zero-as-missing predicts undefined for 240/432 true zero results and 192/864 nonzero results. Word-NB joint 144/1728, target-change joint 0/864; this is intentionally weak and held magnitudes are disjoint, not a broad model generalization conclusion.

DIAGNOSTICS.json.gz is complete deterministic gzip (mtime=0) of machine-readable controls. No actual LLM outputs, remote CI, training admission, or human reviewer judgments. Preserve public held test and evaluate future actual model outputs on dev first with exact IDs and native raw coverage. This panel does not evaluate source reliability, time updates, spontaneous chain-of-thought faithfulness or real-world evidence.
