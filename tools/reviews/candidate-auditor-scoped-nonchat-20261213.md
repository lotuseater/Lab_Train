# Lab_Train candidate JSONL census: explicit chat and derived-evidence classification

13 December 2026. Source contributor Learning_Lab_Reviewer_2, claim [#132 / 7666226806](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7666226806).

## Original problem and decision

The previous `tools/audit_candidate_prompts.py`, Git blob `ebb9cead8565d8e286b3af5742bffe6f69420682`, searches recursively for **all** `.jsonl` under the public candidate roots and requires every record to have `id/source_id` and `prompt/messages`. [Crossmodal's independent source finding](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7666102929) pinned actual v2 temporal evidence sidecars `evidence-{endpoints,first_color,majority,parity}.jsonl`; each has 192 evidence records with `group_id` and `source_ids`, but no training-chat ID/prompt. A strict whole-checkout scan therefore stops with `INVALID_ROW_ID`. That refusal is safer than falsely counting evidence records as questions, but its scope is too coarse to audit legitimate chat files in a candidate that also contains evidence.

The design choice is **opt-in exact classification for one candidate folder**, not a heuristic rule such as "skip any file beginning evidence-" or "ignore records without prompts". Such heuristics could hide malformed training records. Default recursive behavior and all preexisting caller contracts remain untouched. The new mode requires an operator to list EVERY `.jsonl` in one directory as either exact chat or a non-chat evidence sidecar bound to an explicit SHA-256. Anything unknown, unlisted, nested, unsafe or malformed refuses without a partial success report. Evidence rows are read and hash-verified, but not treated as unique training questions.

## New source behavior

`python3 -I -B tools/audit_candidate_prompts.py --candidate-dir candidates/temporal-evidence-constraints-v2-20261213 --chat-file train-endpoints.jsonl ... --derived-file evidence-endpoints.jsonl=<trusted_sha256> ...`

- Only one exact named subdirectory of `candidates/` or `mixed-topic-27b/candidates/`; no globs, `..` or symlink ancestors.
- Chat file basenames and derived file basename+SHA256 must be unique/disjoint. ALL discovered JSONL paths in that named directory must be classified; extra and missing paths refuse as `UNCLASSIFIED_JSONL` and `SELECTED_JSONL_MISSING`.
- Existing chat IDs, prompts, JSON strictness, exact-prompt collision detection, line/file/row budgets and `--fail-on-collision` remain unchanged. An invalid selected chat still refuses.
- Non-chat evidence must be a regular safe JSONL, with strict UTF-8/JSON, nonfinite and duplicate-key rejection, present `group_id`, and **no** `id`, `source_id`, `prompt` or `messages`. Every byte is SHA-256 checked against the supplied value. It is inventoried separately in `derived_nonchat_files`, not added to `rows` or prompt/ID counts. The combined line count is still capped.
- Result `all_jsonl_classified:true` refers ONLY to the selected candidate subdirectory's JSONL, not historical packs or the whole repository. No data is copied, rewritten, admitted, tokenized, trained or deployed.

## Validation and limits

A source-equivalent isolated Python fixture of the new explicit-scope and derived-file functions ran **8/8** positive and refusal cases (0.015 seconds of local wall): valid chat+derived; unknown extra; incorrect derived hash; chat disguised as derived; symlink and unexpected nested JSONL; line budget / NaN; invalid/traversal selector; missing file/default discovery. The actual source additions were reviewed after insertion into the existing module. Existing `tools/tests/test_audit_candidate_prompts.py` was extended from 13 to 21 methods, with positive and negative fixtures for the same class of failures plus CLI and missing newline cases. **The entire modified Python module and 21-method registered unittest suite have not been executed from the native checkout in this ChatGPT session**; they require a normal Python test in an authorized checkout before selecting the tool for use. No CI result or native selected deployment is claimed.

This verification is not a replacement for a full dataset integrity / rights / private evaluation similarity or token-mask check. A caller-provided digest is not independently trusted merely because it matches the same bytes; obtain the digest from a reviewed source identity. There is no new installer, authorization, worker, auto-mirror, API grant, shell endpoint or model operation.

## Owner action

The existing Exp/data steward and Crossmodal temporal-data owner may run the registered unittest suite and the scoped four-chat/four-derived command on a pinned normal Lab_Train checkout. Record the exact selected source blob, four trusted evidence SHA256 pins, chat and derived row counts, whether any source remained unclassified, and the first typed refusal. If the original four evidence files are the only derived JSONL in that directory, expected classification is **four chat files, 1,536 chat rows and four derived files, 768 derived rows**. Actual complete output is not claimed until it is observed with those hash pins. This mode is **read-only prepack inventory**, not automatic dataset approval.

The urgent native Hub/audit publication fix and original Memory200/FAN no-effect requests remain with Astra. This source addition does not justify replay or another training run.
