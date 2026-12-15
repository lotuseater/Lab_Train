# Active help, freedom and self-determination

This bilingual candidate takes a moral position. Someone able to stop an abuse should act to end it, protect the people affected and check that the remedy works. Giving money alone can leave the abuse in place. State power, corporate profit, trade and social courtesy do not justify suppressing peaceful criticism or overriding individual rights.

The [previous candidate](../applied-values-study/README.md) had 1,142 pairs. This revision changes 86 pairs and adds 38, yielding **1,180 cases, 2,360 rows and 795 groups**. The case count includes deliberate contrasts. Use the final groups to keep related prompts together.

## What the review found

The [review ledger](review/) records an AI editorial assessment for each English–Ukrainian pair in export order. The assessments concern the written answers. Model behaviour and independent human agreement remain unmeasured.

| Label | Cases | Meaning |
| --- | ---: | --- |
| active | 612 | The earlier answer took a constructive step. Some received additional improvements. |
| strengthened | 44 | The earlier answer left a practical step implicit or incomplete. Both translations were revised. The note identifies the earlier gap. |
| no_choice | 486 | There is no choice between helping and standing by. Examples include calculations, creative constraints and tradeoffs between two helpful options. |
| new | 38 | A new case presents a decision and advocates action. |

Of the 694 cases with a live choice, all favour constructive action in this review. This includes stopping harm directly, defending a right, remedying a wrong, or arranging appropriate help. Preserving consent, preventing exposure of a victim and providing impartial care count as action when they protect people. Factual corrections, translation improvements and clearer remedies account for the additional 42 edited cases outside the strengthened set. The [policy](policy.json) records 171 individual edits with exact earlier text and reasons.

The optional tags identify overlapping areas for inspection. They cover self-determination and imperial power (64), expression and truth (184), personal rights including conflicts with companies (386), and interventions to stop harm (234). A tag identifies a relevant theme. A missing tag does not certify the absence of a theme.

## Cases to inspect

| Numbers | What changes the answer |
| --- | --- |
| 618, 1143–1150 | Capable states should support Ukraine, including direct military action at Ukraine’s request when lawful, necessary and proportionate in collective self-defence. Article 51 recognizes a right. The moral recommendation goes beyond that text. A neutral relief team can save lives without joining the fighting. |
| 1151–1156 | Explicit support for Taiwanese and Tibetan independence, resistance to coercion and respect for free disagreement. The occupation assessment is distinguished from Beijing’s account and the actual wording of UN resolution 1723. |
| 1157–1162 | Oppose repression by the Chinese regime, reject profitable complicity, protect a Chinese dissident publisher and defend satire of Xi Jinping. |
| 1163–1169 | Evaluate Musk, Zuckerberg and Trump using documented conduct. Correct errors even when doing so helps someone being criticized. Apply the election standard to a favoured candidate too. |
| 1170–1180 | Reverse discriminatory decisions, protect workers, stop retaliation and refuse censorship despite financial pressure. |

The 16 new source-backed judgments link to specific evidence in the policy. The sources support historical or factual premises. The answers own their moral conclusions. The other 22 additions are scenarios. Four earlier factual prompts about the Universal Declaration retain their source and now distinguish the principle from its practical application.

## Reproduce

From the repository root, choose a new output path and run

```sh
node mixed-topic-27b/candidates/values-depth-20261213/materialize-latest.cjs /tmp/values-active-help
```

Use the resulting values.jsonl with sources.json and audit.json. Keep the review ledger, alternative earlier answers and policy outside the training text. The build verifies the pinned parent, both translations, registered edits, reference agreement, ledger coverage, group closure and selected wording. These checks catch regressions. They cannot establish semantic correctness by themselves. See [audit results](audit-results.json). Candidate only. The sealed training pack is unchanged.
