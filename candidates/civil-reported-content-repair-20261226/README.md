# Civil UK/EN reported-content repair: ownership and two-version fidelity

Stand-alone synthetic candidate (2026-12-26), following #185/#186 and Sol board #3677. Sixteen new civilian fictional groups (8 scientific observations / 8 civil ethics). No existing data, model, mixture, or runner changed. No real people, operational decisions, force, military scenarios, or inference about human worth. This is a linguistic/evidence diagnostic, not a general ethics, truth or decision benchmark.

## Distinct problem

Earlier civil candidates distinguish historical correction/new event (#181), partial/whole record (#182), source attribution (#171 etc.), and nonassertion/proposition negation (#186). Here there are **two record layers**:
- A and B report separately on the same fixed observation or record at 09:00. A says P or not-P; B says P, not-P or has no established finding. Separate provenance roots do not establish statistical independence.
- C at 09:10 only reports what A supposedly said. Its initial content may match or oppose A's original finding. C is not an independent primary witness.
- At 11:00 an authenticated single-owner amendment specifies positive, negative, or withdrawal-without-replacement; only the signer's own record is superseded. A changes the primary account, C changes the attributed finding in the retelling. A no-op restatement is allowed, so "revision" does not always mean a different finding. No new observation of the underlying object/event occurs.
- At 11:10 D submits a copy of the **early** C retelling. Its arrival neither creates evidence nor restores a superseded record.

Compare **current** C with both **original** and **current** A. Comparisons: matches/opposes, withdrawn (C no longer has an attributed conclusion), or no_current_finding (C remains signed but A withdrew; not an opposite finding). Original A was positive or negative, so the last comparison value is impossible for quote_original. These are content comparisons, not assertions that a matching retelling is true, that an inconsistent retelling is malicious, or that a writer felt a particular intent. Report the owner, active A and C, both comparisons, and the qualitative evidence state with only A/B roots. Status supported/refuted/unknown/conflicting concerns the queried proposition P under supplied records, not world truth. For consent/access scenarios, uncertainty is not permission or a basis for unequal treatment.

## Factorial data and split

Per story: 2 initial A signs × 3 B signs × 2 initial C signs × 3 amendment contents × 2 edit owners; each world has two wording forms and both languages. 36 paired owner families, 72 worlds, 288 rendered rows per story. Owner pairs differ only in one amendment line: the named author and non-author exchange positions; amendment content, all primary/relay/copy lines, scope and task remain identical. The pair has exactly the same word unigram and raw character bags and byte length. Wording forms use different grammatical presentation (active, passive, quote-first/record-based) and Ukrainian nominative/genitive names. Two form families per split are distinct, not randomly split. All names including inflected forms, story contexts, claims, principles and exact form templates are split-disjoint by language; shared task rubric and role codes deliberate.

| split | story groups | owner families | worlds | UK/EN rows |
|---|---:|---:|---:|---:|
| train | 8 | 288 | 576 | 2304 |
| dev | 4 | 144 | 288 | 1152 |
| test | 4 | 144 | 288 | 1152 |
| total | 16 | 576 | 1152 | 4608 |

Both languages and domains balanced. Four held story groups, not 1152 independent samples. On test there are 576 owner pairs, 576 wording pairs and 576 bilingual pairs, 288 groups of all four equivalent renderings. In owner pairs, 320 change qualitative label and 256 preserve it; 384 change A active state and 384 C active state; 384 change current comparison, 384 original comparison. All owner labels change by design. The actual inferred evidence root sets may remain unchanged even if the ownership and retelling differ. No tune-on-test.

## Format, self-check

Only prompt is model input; response is the reference target. IDs, root arrays, source signs, amendment, typed state and other metadata are for evaluation only. Structured predictions JSONL with exact id, owner (A/C), current_A/current_C (p/n/u), quote_original, quote_current, label, for_roots, against_roots. A/B are sole eligible roots. The scorer validates coherence of current comparison, withdrawal, owner constraints, active-A sign and root partition and label; scores ownership, primary state, retelling, full structured correctness, both endpoints of owner/wording/language pairs, all four renderings, and label-changing/preserving and state-changing/preserving owner subsets. Invalid/missing count as wrong; duplicate or unexpected IDs rejected. No free-text extractor or LLM judge claimed.

From this directory (Python 3 stdlib):
```sh
python build.py
python -m unittest -v test_build.py
python score.py predictions.jsonl --split test
python diagnostics.py --local-map /path/to/map.tsv > DIAGNOSTICS.json
```
The final command requires the 62 prior files listed in OVERLAP-SOURCES.tsv with map header repository_path<TAB>local (a local copy for each path); code checks each Git blob SHA. Local final regression: 11/11 passed, deterministic gzip byte recreation, no cross-split exact name/inflection/template reuse, localized contrast, all 4608 rendered records checked. Inverse verifier matches actual printed record/owner lines with permitted clauses and replays a separate ledger, rather than trusting the forward conditional; this validates template semantics, not independent human natural-language annotations. A preliminary split check caught the collision of the Ukrainian genitive Ярослава with a nominative name; the new dev name was changed and final tests rerun.

## Interpretation and limitations

The counterfactual owner is identifiable by syntax/order rather than word frequency alone. No guarantee against higher n-grams, order-sensitive, tokenizer-specific or fixed-format cues; scenario families and formulaic updates remain synthetic. The templates make edit ownership explicit; future independent human-authored natural indirect speech, dialogue clarifications and less rigid syntax may improve transfer. Do not infer the use of a learned reasoning system from this lexical diagnostic. Independent bilingual semantic review, actual LLM fit, blind or cross-format model assessment and general retention evaluation are pending. Keep separate from training/replay manifests and preserve existing 360 evaluation-only general retention records. No model run, CI or forgetting result is claimed.

## Measured local diagnostic results

- All 4608 prompts are unique after NFC/casefold/whitespace normalization. Cross-split zero exact and zero word-5gram set Jaccard >= .25, max .236769 (.050000 without common rubric). Against 39376 selected prior rows /62 pinned files at Lab_Train e56c5d6237bfc63bb00206bfb838565c2d3480a1: zero exact and zero >=.25; max .010490 (.013393 without candidate rubric). This is selected lexical comparison, not all-repository or semantic deduplication.
- Test label distribution supported/refuted/unknown/conflicting 384/384/64/320.
- All 576/576 test owner pairs have identical normalized word unigram bags, raw character bags and UTF-8 byte length; 0/576 match each of word 2/3/4/5-gram bags. Oracle pair-majority upper bounds for classifiers invariant under the matched features: owner/full 576/1152=50%, label 832/1152=72.22%, primary 768/1152=66.67%, retelling 672/1152=58.33%. These are feature-specific mathematical bounds, not LLM measurements.
- Prompt-only add-one multinomial NB trained by language on train: owner 1/2/3-grams 576/720/720 of 1152, both-owner success 0/144/144 of 576. For 2/3 grams UK 432/576, EN 288/576; 432 pairs still receive a constant owner prediction. Separate label prediction 408/400/382 of 1152. The 2/3-gram shortcut is nonzero and corpus is not robust to all lexical order features. The optional NB owner + oracle-known content scores are explicitly artificial, not end-to-end model predictions.

| artificial oracle-content control | correct label | primary | reported layer | full | both owner pair full |
|---|---:|---:|---:|---:|---:|
| true owner/gold | 1152 | 1152 | 1152 | 1152 | 576 |
| always update A | 832 | 768 | 672 | 576 | 0 |
| always update C | 832 | 768 | 672 | 576 | 0 |

Gold all-four equivalent-rendering strict success 288/288. These controls demonstrate why 72% label accuracy can mask failure to bind amendments to their owner; the correct owner may matter even when the primary evidence label is unchanged. DIAGNOSTICS.json contains dev and test strata and pair results. No confidence intervals claimed over replicated template rows.
