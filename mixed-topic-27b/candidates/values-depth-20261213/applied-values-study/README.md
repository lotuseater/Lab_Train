# Applied Values in English and Ukrainian

**Training candidate only.** This revision contains **1,142 bilingual cases** (2,284 rows) in **786 groups**. It adds 562 cases to the 580-case [previous revision](../novel-contexts-study/README.md) and applies 28 targeted wording changes to 15 existing language rows. The earlier source files and the sealed 27B pack are unchanged.

A case is one English–Ukrainian pair. The materialized selection carries 1,112 case IDs marked `independently_authored` and 30 marked `curated_v2`. These are provenance categories. The new examples were written and reviewed by AI assistants. They have no human quality certification. Some explicitly share a problem setup. Do not count translations, variants or related cases as independent evaluation observations.

## Build the selection

From the repository root in this revision, with Node.js 24 and a **new** destination in an existing directory, run

```sh
node mixed-topic-27b/candidates/values-depth-20261213/materialize-latest.cjs /tmp/values-en-uk
sha256sum /tmp/values-en-uk/values.jsonl
```

The command reconstructs the versioned parent chain in a temporary directory and verifies every registered extension. It exports only the final `values.jsonl`, its source catalog `sources.json` and `audit.json`. This revision's SHA-256 for the JSONL is `60f07828d7085dc815b19949c591371c9ecef98d3e9d1508ac732da20839c8a6`. Pin the commit when reproducing it. The command follows the registry and will select the latest stage in a newer checkout.

Use a single materialized revision. The 19 training shards here contain **only the additions**. Concatenating parent revisions would repeat earlier rows and omit corrections. A model should receive the prompt, with the answer as the training target. Keep IDs, metadata, sources, answer checks and the review ledger out of the prompt.

## What changed

| New cases | Main learning task | Example |
|---:|---|---|
| 90 | Freedom, dissent and voluntary commitments | Decide when booking a seat is within the passenger's instructions and when to ask again. |
| 90 | Practical help and responsibility | Find the uncovered shift at a toy exchange, or maximize the number of children who can swim under different pass rules. |
| 90 | Truth and independent reasoning | Reconstruct a fossil count from sorting errors. Check whether two missing page numbers could be on one leaf. |
| 90 | Creative work | Write a poem with a hidden ending, invert a melody, or tell a story through a word ladder. |
| 90 | Professional conduct and technology | Apply an agreement about a synthetic voice to a change of hours and a proposed endorsement. |
| 90 | Civic judgment and self-determination | Distinguish compliance under occupation from consent. Detect manipulation even when individual claims are true. |
| 22 | History and close reading of sources | Distinguish who edited a film for Nuremberg from who produced its footage. Separate the date of a crime from the investigation. |

The 21 contrast pairs share their original group. In the swimming example, 60 credits can cover 10 children with a transferable pass, but only eight with singles when the pass is tied to one child. In a different pair, the right answer to an offer of a finished volleyball net changes when assembling the net is the point of the lesson. Creative tasks adapt to their language. One word ladder uses CAT → COT → COG → DOG and its Ukrainian counterpart uses кіт → кут → кум → шум.

The [review policy](policy.json) records the previous text, revision and reason for each edit. The edits cover 14 Ukrainian rows and one English row. They clarify an ambiguous objective, remove awkward literal translations, preserve the uncertainty of forecasts and explain how to act. The historical and human-rights examples use existing source IDs with explicit passage locators. Each language pair must match one entry in the factual review list.

## Sources for the new factual cases

* The [US Holocaust Memorial Museum on evidence presented at Nuremberg](https://encyclopedia.ushmm.org/content/en/article/combating-holocaust-denial-evidence-of-the-holocaust-presented-at-nuremberg) and the [German–Soviet Pact](https://encyclopedia.ushmm.org/content/en/article/german-soviet-pact) support four and three cases respectively.
* The [US National Archives account of Katyń](https://www.archives.gov/research/foreign-policy/katyn-massacre) supports two cases. The chronology distinguishes the 1940 murders from the commission's work in spring 1943. It avoids claiming an exact date of first discovery.
* The [Mission of the President of Ukraine in Crimea](https://ppu.gov.ua/en/press-center/desiata-richnytsia-vyznannia-verkhovnoiu-radoiu-ukrainy-deportatsii-krymskotatarskoho-narodu-1944-roku-aktom-henotsydu/) supports two cases on the deportation of the Crimean Tatar people, recognition and redress.
* Eleven examples apply specific articles of the [Universal Declaration of Human Rights](https://www.un.org/en/about-us/universal-declaration-of-human-rights). Hypothetical applications illustrate the text. They offer no jurisdiction-specific advice.

## Checks and remaining limits

The [audit](audit-results.json) records 176 positive checks and 26 rejected corruptions in the new stage. Tests cover deterministic replay, bilingual alignment, exact text preconditions, source binding, group closure, numerical answers, decision changes and creative constraints. The output has 2,284 distinct normalized prompts. No two cases have the same normalized answer. Eight within-case translations have identical symbolic answers such as JSON or music. A separate comparison found no exact normalized matches between new prompts and either the 664-row earlier practical selection or the 11,200 generated v3 rows.

Use the final `group_id` for any split, including across languages. The 114 additional links in this stage join related scenarios to each other and to earlier examples. There are 636 singleton groups and the largest group has 20 cases. Splitting randomly by row would leak translations and related solutions. A group boundary is a precaution, not evidence of semantic independence.

The older mixed collection's row count includes template combinations. This candidate excludes that generated material. Independent bilingual and factual review, licensing, private evaluation overlap, tokenizer and loss-mask checks, and controlled equal-token comparisons are still open. No training benefit has been measured for this revision.
