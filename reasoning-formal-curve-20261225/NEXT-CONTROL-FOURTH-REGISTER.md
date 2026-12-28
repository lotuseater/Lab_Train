# Stage B2: matched fourth-register control

Date: 2026-12-29  
Status: protocol proposal only. No dataset, model, queue, or active run is changed by this document.

## Evidence being extended

The Stage B2 reproduction record in the companion repository reports six passing receipts: two seeds for 48 vs 72 taught formulations, plus the 72-place no-word-places control. The host (Qwen3.5 2B) and typed specialist (20,179,371 parameters) were fixed; only the 9.5M-parameter glue was trained for 3,000 updates, batch 32, LR 3e-4. On the same 768 held problems from the fourth writer/register, exact formalisation rose from 341/1,536 (22.20%) at 48 to 724/1,536 (47.14%) at 72. The reproduction record correctly warns that these are two seed evaluations of the same problems, not 1,536 independent worlds, and that this endpoint is not free-text answer accuracy.

The exposure audit (BOARD 8665) finds the 48 and 72 banks contain the same 20,000 worlds, 137,109 statements, 157,109 wording slots and 3,000 x 32 updates. The wording draw changes from 642 to 1,041 distinct (operator, template) pairs; the 72 bank has 2.5% fewer prompt characters, while exact tokenizer-token totals were not reported. Thus unique worlds, slots and row reads do not explain the gain. Remaining uncertainties include author/register diversity, exact token exposure, operation-family generalisation, and the absent upstream host weight/tokenizer fingerprint.

## Recommended next control: fixed 48-template dose, three vs four training registers

Do not simply append another 24 templates and call the result a register-diversity effect. That would confound writer count with template count and token dose.

Build two new, immutable training banks from the same 20,000 training worlds and the same formal records:

- **48-3R balanced:** 16 templates per slot from each of the three existing taught writers (lesson writer, Gemini, GlueTrain).
- **48-4R balanced:** 12 templates per slot from each of those three writers plus 12 from a genuinely new fourth training writer.

The inventories support this exact match: the smallest existing writer/slot inventory is 17 Gemini templates, so 16 per writer is feasible for 48-3R; the new author need supply only 12 accepted templates per slot for 48-4R. Both arms therefore have exactly 48 distinct taught templates per slot, identical world/statement/slot counts, the same target masks and row order, and no extra supervised examples. Select forms deterministically with a recorded seed and stratify by slot, polarity, construction family and token-length bin. Use the pinned Qwen tokenizer to report exact input and target token counts. Prefer exact token-budget matching; if exact equality is impossible without changing examples, pre-register a tight tolerance and report both raw counts and per-slot distributions. Keep updates, batch, optimiser, LR, sampling order, cache, host, specialist, glue architecture and all other settings identical. Run at least the existing two seeds; a third seed is useful if capacity allows, but do not consume active GPU resources or duplicate queued work.

This is the cleanest next causal control: it holds total template dose fixed while changing how many independent registers contribute. It deliberately uses a matched 48-template dose rather than appending to the 72 bank, so it does not confound writer count with total template count. Retain the existing 72-3-writer checkpoint as the current candidate; do not overwrite its bank or receipts.

## Obtaining a genuinely new fourth training register without held-world leakage

The current w72/other.jsonl.gz is the fourth writer's held register (gluesol-held-en.json, 417 accepted templates), but the Stage B2 receipts have now read it. It is therefore a historical paired diagnostic, not a blind confirmatory holdout for any further model selection. Preserve it byte-for-byte for continuity and report it separately; do not call it an untouched sealed test, and do not promote its templates into training.

Commission a new independent author (a different author/model identity from the lesson writer, Gemini, GlueTrain and GlueSol) using only an abstract typed schema:
- slot names and their exact logical/probability meaning;
- placeholder types, number ranges, quantifier scope and polarity requirements;
- grammatical constraints for English and Ukrainian if bilingual coverage is intended;
- adversarial semantic checks expressed as abstract invariants, not rendered held examples.

Do not provide the author with any train/dev/held prompts, rendered templates from existing writers, words, other, held_all, world IDs, answer keys, or prior failure examples. Ask for a larger candidate pool (e.g. 30 constructions per slot, with at least 18 accepted per slot so 12 can train and at least 6 remain held) with explicit author provenance and a short construction rationale. The author should work from schema and placeholders only, not from concrete worlds.

Before rendering, freeze and hash the world split and the author brief. Independently screen candidates for semantic equivalence, grammaticality, novelty against all existing taught and held templates, and slot/polarity correctness. Use the exact engine and mechanically generated boundary cases on a separate development-only set; record rejected candidates and reasons. Do not tune the author or rewrite candidates after anyone has inspected the sealed evaluation outputs.

For the balanced training arm, select 12 accepted templates per slot from the new author and render them only on training-world IDs. Keep all dev/words/long/held_all/other world IDs and answer keys out of the training pack. Reserve at least six disjoint templates per slot from this author for a same-author unseen-template diagnostic. For a genuinely blind external-register test, commission a separate fifth author using the same schema-only brief, without exposing any prompts, templates, world IDs or answers; use that author's templates only on fresh latent worlds generated after the world split is frozen. Keep the fresh-world answer key outside both authoring and training. Reserve at least one entire operation family from training and authoring for a separate transfer panel. The previously read 417-template GlueSol other remains a secondary historical diagnostic, not confirmatory evidence. The held evaluator should join by immutable world IDs and template IDs, not row position.

## Evaluation and leakage controls

1. Keep the original 768-row other split and all original receipts immutable. Read the same exact rows for the 3R and 4R arms as a repeated historical diagnostic only; do not treat it as blind confirmation because Stage B2 has already reported its results.
2. The primary confirmatory panel must use fresh latent worlds and a fifth-author register, with world IDs and a whole operation family excluded before wording generation. This is separate from same-world/new-wording evaluation.
3. Report exact problem accuracy, all required statement bits, complete-world accuracy, and per-slot/per-operation results. Cluster uncertainty by latent world; multiple formulations of one world and multiple seeds are not independent observations.
4. Report paired per-world discordances (4R right/3R wrong and reverse), paired confidence intervals or a cluster bootstrap, plus per-seed results. Do not pool seeds as independent examples.
5. Report input tokens, target tokens, padding, row count, unique worlds, unique templates, writer provenance and exact data hashes for every arm. Fail closed on missing, duplicate, reordered or substituted IDs; verify raw source row counts and ordered-ID digests before parsing.
6. Keep exact formalisation, ordinary free-text generation, and end-to-end joint host/specialist/glue quality as separate endpoints. A frozen-host gain does not establish joint-system gain.
7. Before any model run, obtain the original host weight/config/tokenizer fingerprints for the existing B2 receipts if recoverable. Record uncertainty if not. No new model copy is required.
8. No GPU run is authorized by this protocol. First prepare and independently audit the banks and compare manifests; only then request a non-duplicative, resource-approved experiment.

## Decision rule

Promote the 4R bank only if it improves the prespecified paired held-register and fresh-world endpoints without a material regression in exact statement correctness, complete-world accuracy, or token-normalised performance. If 4R improves only on the new author's own templates but not on the sealed GlueSol register or fresh worlds, treat that as author-specific adaptation, not general register transfer. If 3R and 4R are indistinguishable, retain the simpler 3R bank. A separate operation-family holdout is required before claiming broader mathematical generalisation.