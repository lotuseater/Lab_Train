# Independent bilingual values and politics expansion (2026-12-13)

**Status: candidate, not admitted.** Complementary to the pinned v3 candidate, not a replacement. No paraphrase generator. Each question and answer pair was individually authored in English and Ukrainian, with one version per language.

| Section | Question cases | Rows |
|---|---:|---:|
| Historical crimes and historical evidence | 16 | 32 |
| Additional concrete history and civil liberties | 28 | 56 |
| Imperialism and colonialism | 12 | 24 |
| Propaganda and evidence | 16 | 32 |
| Ukraine | 16 | 32 |
| Taiwan | 14 | 28 |
| Tibet | 14 | 28 |
| Active protection and responsibility | 24 | 48 |
| **Total** | **140** | **280** |

43 cases are dated factual questions with source references; 97 are individually authored scenarios. Some scenarios have references for context. The material includes the Molotov–Ribbentrop Pact, Soviet occupation of Baltic states, Winter War, Katyń, Holodomor, deportation of Crimean Tatars, Hungary and Czechoslovakia, research on China's Great Leap Forward, Xinjiang, Hong Kong, Ukraine, Taiwan's international status and Tibetan political and cultural rights. The answers distinguish source findings, statements of political actors, evidence, historical dates, and normative or scenario reasoning. The active-protection section tests concrete assistance, prevention, effective delegation, accountability, protection of witnesses, urgency, consent, and the difference between verified results and public gestures. Courtesy does not replace prevention or truth. No operational instructions for harming people.

## Selection and checks

Use only entries with manifest role `training`. The v3 pin is `6b0576cd7652278a2767a3f836db553ec32e4fab`. Adding this expansion to v3 would give **11,666 rows and 1,353 distinct case IDs**, before semantic screening. Unlike the v3 material, this expansion has no repeated wording forms: 140 base cases, two language rows per case. These are independently written questions, not a claim that every case is unrelated to all other concepts. Related factual and ethical themes are intentional.

The exact normalized prompt comparison against all 11,386 reconstructed v3 rows found zero matches. A same-language three-word-shingle similarity check against the first wording per v3 case found a maximum similarity of 0.316; this is a limited lexical check, not a semantic-leakage test. The `split-links.json` file records thirteen conservative co-splitting clusters, including relationships with v3. Merge group IDs transitively across these links, both languages, and any other discovered semantic neighbors. Prefer group-balanced sampling, not treating v3's ten forms as ten independent cases. Never use public training material as blind evaluation.

```sh
python3 -I -B verify.py
# Optionally, with the pinned v3 candidate checked out:
python3 -I -B verify.py --v3 ../values-politics-bilingual-20261213-v3
```

Sources: 36 individually identified source references in `sources.json`; dated factual targets were drafted against retrieved public reference material, primarily UN documents, ICRC, historical archives and scholarly or institutional records. Source text was paraphrased, not imported as a corpus. Some historical sources and source summaries are secondary/attributed; check exact dates, scope, wording and interpretation in independent review. Original authored material; outbound reuse license to be established by owner.

Verification in this session: structural/identity checks on all rows, complete bilingual pairs, exact normalized prompt uniqueness against v3, source-reference presence and remote Git blob checks. Python verifier supplied, not executed in this environment. Independent factual and Ukrainian-language review, broader semantic overlap and private-holdout checks, rights, tokenizer/loss mask, selection, and actual model evaluation remain outstanding. The existing sealed pack is unchanged.
