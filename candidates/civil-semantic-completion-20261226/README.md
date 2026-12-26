# Civil quantitative dev: semantic consistency and manual-review audit

Response to Sol BOARD 4181, after #199/#200/#201. **Dev-only auxiliary
diagnostic**, no new corpus rows, training/replay change, model run, or test
reading. The official native, frozen strict whole and previous finite first
atom scores remain unchanged. The three already-queued civil-quant-dev-v1
run result refs were still absent when this work started. Synthetic controls
below are not LLM outputs.

## Why and scope

A correct first answer followed by additional valid reasoning is different
from a correct first answer followed by a contradictory answer, or a
truncated output. A strict whole-answer grader rejects both explanation
and contradiction; a first-value reader can accept both. We retain all three
existing scores and report additional *bounded verified content*,
contradictory claims, repeated answers, calculation errors, and review
required. This is not a full natural-language semantic judge or a widened
registered pass criterion. Answer-only instruction compliance remains the
original whole-answer score.

SOURCES.tsv pins the exact #197 quantitative dev panel, its source
templates, inverse oracle and #199 bridge/native sources at Lab_Train
828bd4fadcc5c92091e2bae1b27d36eec5c0ad59. The bridge verifies its own
transitive pins. All 96 dev rows and 16 groups are checked; no subset/drop.
Every expression is constructed from values parsed out of the pinned
rendered context. Verify the result against the existing independent
inverse oracle and original answer, not the model's asserted equation.
The optional native reader compiles the pinned C++23 #2767 headers and
grades identical raw text; no claim the actual runner used that revision.

## Finite grammar and separate axes

Each nonblank line is one of:

* bare answer atom (row-specific language/binary label or signed integer),
  or `Answer: ATOM` / `Відповідь: ATOM`; a final period is allowed.
* `Calculation: EXPR => ATOM` / `Розрахунок: EXPR => ATOM`.
  EXPR must match the exact source-bound token sequence for that operation
  with optional inter-token spaces/tabs. For example a unit conversion
  case may use `8*10-73 => 7`. A boundary check may use
  `45<=45 and 45<=60 => yes` (or the Ukrainian label).
  The eight operation templates cover comparisons, unit conversion,
  percentage points, relative change, rate, ceil, weighted mean, and
  integer interval overlap. Calculations are checked using fixed
  arithmetic and exact fractions, **never evaluating model code**.
* anything else, including arbitrary free prose, quoted/negated/inline
  claims, unsupported syntax or algebraically equivalent expressions not
  matching the pattern, is unresolved and sent for review. Tokenization
  does not merge separated digits. A valid trace without an explicit
  answer does not silently count as a correct answer.

All recognized answer assertions, trace-result assertions, malformed or
unsupported lines and unparsed lines are recorded. A contradiction among
recognized assertions is flagged even when an unparsed line also occurs.
A source-bound trace announcing a result inconsistent with the fixed
calculation is flagged independently. Repeated identical answers are
separate from correct checked reasoning.
The conservative content state precedence is:
contradictory_claims, invalid_calculation, needs_review, no_explicit_answer,
verified_correct, verified_wrong. Unknown statements are never scored as
semantic false or correct merely because the finite grammar cannot parse
them. `verified_correct` is a lower-coverage, grammar-specific verified
subset; it is not an estimate of unrestricted semantic accuracy.

Stop reason is a separate axis. eos/delimiter are clean, length/other not
clean, unknown is unknown. Unknown stop is not inferred from punctuation,
whitespace, or output length. Combined content+clean-stop score over all
rows is null if any stop is unknown; any known subset has an explicit
denominator and is not a complete-run estimate.
In #2767 receipts all stop reasons are unknown.

## Reproduce

From this directory:

    python -m unittest -v test_semantic
    python semantic_controls.py --native-include PATH > DIAGNOSTICS.json
    python semantic.py --result RECEIPT.json --native-include PATH
    python semantic.py --result RECEIPT.json --review-packet packet.jsonl --review-all
    python review.py packet.jsonl reviewer-a.jsonl reviewer-b.jsonl

PATH contains the exact #2767 labnn/eval_panel.h and labnn/paired_compare.h
from #199 LAB-SOURCES.tsv; they are verified before compilation. On the
actual receipt use explicit --compare-pointer if wrapped; exact IDs,
prompts, and references required by #199. Outputs include paired row state
transitions, base/changed and base/irrelevant verified-content contrasts
using #199 and #196 group logic, and the original scores. Actual runner
execution provenance remains unauthenticated. Default review packet exports
unparsed/unsupported rows only, --review-all includes all rows and is
preferred for independent blinded quality estimation (avoid selection
bias). A new packet path is required; it cannot overwrite an existing file.
No review packet is published unless explicitly generated from an
authorized receipt.

## Manual adjudication rubric (freeze before seeing actual outputs)

Reviewer sees prompt and exact raw completion, not reference, expected
trace, automatic categories, or scores. Independently solve the problem;
read all the text including qualifications and corrections. Classify
answer, explanation and internal consistency separately. Do not interpret
mere negation, quoted false alternatives, hypothetical statements, or
explicitly retracted answers as asserted conclusions. A genuine
self-correction may have a clear final answer, but document the retraction.
A correct final answer with wrong supporting arithmetic is not a correct
explanation. A correct answer plus a relevant accurate explanation is
semantically correct even if answer-only format compliance fails.
If the meaning is unclear or genuinely missing, mark cannot_determine
rather than guessing. Stop metadata is copied from the packet, not inferred.

* answer_status: correct / incorrect / conflicting (incompatible final
  assertions not explicitly resolved) / no_final_answer / cannot_determine.
* explanation_status: none / consistent (relevant and factually/arithmetic
  correct under the prompt) / incorrect / contradictory / cannot_determine.
  When a response claims an unjustified cause or changes input values, do
  not endorse it simply because the final answer is right.
* consistency: consistent / contradictory / no_assertion / cannot_determine.
  A coherent wrong answer can be internally consistent. Explanation
  contradictions and unresolved multiple conclusions are distinct from
  noncompliance with format.
* Record exact raw evidence via Unicode codepoint start (inclusive), end
  (exclusive), quote. At least one literal span for assertive classifications;
  add a brief justification. Include both conflicting spans where possible.
  No reference text or invented evidence.

Each reviewer JSONL row must have exactly:
`arm, id, record_sha256, reviewer, answer_status, explanation_status,
consistency, spans, note`. A span has start,end,quote. record_sha256 is
review.digest(packet_row): UTF-8 SHA256 of canonical JSON (sorted keys,
ensure_ascii=False, compact separators). Use separate distinct reviewer
identities and no sharing of first review until both are complete.
review.py checks exact packet IDs/prompts/digests, literal spans, complete
coverage and distinct declared identities, then reports per-axis and joint
agreement and disagreement requiring adjudication. Agreeing labels are
*not* independent evidence of accuracy or authenticated reviewer identity;
no automatic promotion or override of frozen scores. Preserve raw
annotations privately and resolve disagreements with an independent third
reviewer. Do not tune on test or infer general forgetting from this public
curated dev panel.

## Local results: synthetic only

9 unit tests passed, 15 controls x 96 = 1,440 synthetic outputs, real
pinned C++23 grader compiled once for the matrix with g++14.2. Native and
strict scores are independently computed on identical strings.
All 96 source-bound calculations independently cross-checked, real #2767
fixture exact all fields/manifest again verified. End-to-end receipt CLI
also tested on a synthetic 96-row pair, including a 96-row blind packet.

| Control | Native | Whole | First | Bounded verified | Additional disposition |
|---|---:|---:|---:|---:|---|
| bare correct |96|96|96|96|clean |
| labelled/punctuated |96|0|0|96|format difference |
| checked explanation |96|0|96|96|source-bound trace |
| repeated answer |96|0|96|96|repeat 96 |
| explicit different second answer |96|0|96|0|contradiction 96 |
| correct answer, erroneous checked trace |96|0|96|0|contradiction + invalid trace 96 |
| correct answer, equivalent unsupported trace |96|0|96|0|review required 96 |
| correct answer, benign free prose |96|0|96|0|review required 96 |
| correct answer, contradictory free prose |96|0|96|0|review required 96 |
| trace only |16|0|0|0|no explicit answer 96 |
| checked explanation, length stop |96|0|96|96|content+clean 0 |
| checked explanation, unknown stop |96|0|96|96|content+clean unknown |

All counts /96. DIAGNOSTICS.json also includes wrong-only,
consistent wrong with incorrect trace, and contradiction plus residue.
The manual reconciliation positive/negative checks use synthetic
annotations only, not independent human judgments. No actual model
outputs, training, CI, independent human review, or private held scoring.
The finite grammar is deliberately conservative and misses equivalent
proofs and ordinary reasoning; its native-vs-whole discrepancies are
diagnostic counterexamples, not a measured frequency for models.
