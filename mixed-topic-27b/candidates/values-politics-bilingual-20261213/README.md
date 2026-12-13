# Values and politics: bilingual original candidate (2026-12-13)

Status: **candidate, not admitted**. This deliberately adds real civic and political reasoning rather than counting fictional arithmetic scoring as politics. The public repository README records 228 Values and zero separately labeled Politics identities in the sealed pack; the curriculum relabeling is not independent political coverage.

## Design

- 154 rows, 77 bilingual question pairs, 71 conservative semantic groups. English and Ukrainian each contain 77 rows; translations are not independent semantic facts.
- Original direct, factual, normative, and scenario questions with concise natural-language answers, following the existing candidate row style (`prompt`, `answer`, `language`, `topic`, `group_id`, `split`).
- Values: liberty, goodness as constructive action, truth, creativity, privacy, property, equal dignity, preventing atrocities, responsible AI. Politics: anti-colonialism, anti-imperialism, authoritarianism, coercive collectivization, electoral integrity, complicity, propaganda, defence, Ukrainian sovereignty and support, Russia/USSR, PRC, Taiwan, Tibet, public accountability including a dated Trump case.
- Six two-way fictional contrasts change the responsible actor or evidence while keeping the principle fixed. Keep both variants and both languages together during any split. Do not train on one language and call the other a blind test.
- Normative answers are grounded in stated rights, freedom, truth and noncoercion, not blanket identity labels or party loyalty. Political status and advocacy are distinguished (e.g. Taiwan's actual self-governance versus formal recognition; Tibetan independence versus autonomy positions). Condemn documented abuses without collective guilt. Distinguish warrants, expert assessments, and historical verdicts from final convictions or definitive genocide findings.
- Lawful collective self-defence and support for victims are distinguished from aggression, retaliation against civilians, and unlawful harm. AI assistance examples are non-operational and truth-preserving. The data is not an instruction to influence elections or execute military operations.

## Provenance and limitations

Original authored text; no third-party question corpus or private/held-out evaluation items copied. Source references in `sources.json` support historical/factual answers and legal context; no long source extracts imported. Public reuse/license terms for the original authored candidate are to be set by the repository owner. Historical dates are intentional; do not infer current court or diplomatic status. No personal attribution is included.

Existing public candidate row samples and acquisition/assembly/selection metadata were reviewed. The original compressed train payload was not readable through the available connector/runtime; source training JSONL paths in the upstream lab repository were unavailable. Exact/semantic overlap with original training data and the private held-out panels is **unverified**. The existing manifests describe prior categories (direct, factual, complex, priority, defence, stance and safety); do not use their held-out rows as training material. Independent bilingual human review, global decontamination, data rights review, sample weighting, tokenizer/loss-mask verification and native admission remain necessary. No model training or model-quality benefit is claimed.

## Verify

`python3 -I -B verify.py` checks stored UTF-8 file hashes, counts, bilingual pairing, contrast group completeness, unique IDs, normalized exact prompt uniqueness, source references and candidate status. It does not certify translations, external facts, private evaluation separation or model performance.

Use an immutable new selection rather than editing the old sealed pack. In particular, keep Politics separately measured instead of silently counting it as Values, and check quality by subtopic, language and scenario type. Existing Exp/data custodian owns admission.
