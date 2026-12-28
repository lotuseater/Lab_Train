"""Bind native reader exports to the selected rows and the historical census."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from build import LEGACY_GUARDS, TextBudget, accumulate_length, data_sources, digest, read


def verify(candidate, external, native_selection, native_historical):
    _, inputs = data_sources(external)
    census = json.loads((candidate / "CENSUS.json").read_text())
    for name, expected in census["files"].items():
        if digest(candidate / name) != expected:
            raise ValueError(f"candidate digest mismatch: {name}")
    excluded = {r["id"] for key in LEGACY_GUARDS for r in read(inputs[key])}
    historical = defaultdict(Counter)
    with native_historical.open() as native:
        for line, row in zip(native, read(inputs["topics21"]), strict=True):
            identifier, prompt, answer, _, _ = line.rstrip("\n").split("\t")
            if identifier != row["id"]:
                raise ValueError("historical ID or order mismatch")
            if identifier not in excluded:
                for key in ("all", f"{row['topic']}/{row['language']}"):
                    accumulate_length(historical[key], TextBudget(int(prompt), int(answer)))
    if dict(historical) != census["historical_topics21"]:
        raise ValueError("historical tokenizer totals disagree")

    groups = defaultdict(list)
    histogram = Counter()
    group_histogram = Counter()
    language = Counter()
    with native_selection.open() as native:
        for line, row, example in zip(native, read(candidate / "selection.jsonl.gz"),
                                      read(candidate / "train.jsonl.gz"), strict=True):
            identifier, prompt, answer, kept_prompt, kept_answer, statements = line.rstrip("\n").split("\t")
            if (identifier != row["id"] or identifier != example["id"]
                    or int(prompt) != row["prompt_tokens"] or int(answer) != row["supervised_tokens"]
                    or prompt != kept_prompt or answer != kept_answer or not statements.isdecimal()):
                raise ValueError(f"non-identical or incomplete native layout for {identifier}: {statements}")
            groups[row["group_id"]].append(int(statements))
            histogram[int(statements)] += 1
            language[example["language"]] += int(answer)
    for sizes in groups.values():
        group_histogram[max(sizes)] += 1
    if sum(histogram.values()) != census["candidate"]["all"]["rows"]:
        raise ValueError("native selection row count mismatch")
    return {
        "source_revision": "77ada5e54f3bd9e3e994fd2bb999e4a9e499948e",
        "reader": "text-rows-3, C++ PCRE2, plus Stage C text_row and make_glue_row",
        "historical_rows_read": historical["all"]["rows"] + sum(
            row["id"] in excluded for row in read(inputs["topics21"])),
        "historical_topic_language_census_matches": True,
        "selected_layouts_pass": sum(histogram.values()),
        "selected_groups": len(groups),
        "selected_answer_tokens_by_language": language,
        "statement_count_histogram": histogram,
        "max_statements_within_group_histogram": group_histogram,
        "native_selection_tsv_sha256": digest(native_selection),
        "native_historical_tsv_sha256": digest(native_historical),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate", "external", "native-selection", "native-historical"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.candidate, args.external, args.native_selection, args.native_historical),
                     indent=2, sort_keys=True))
