"""Emit the native check stream and report pinned context lengths."""

import argparse
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

from jinja2 import Environment
from tokenizers import Tokenizer

from build import HERE, read

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=HERE / "data")
    args = parser.parse_args()
    for path, pin in (
        (args.tokenizer, "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"),
        (args.template, "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"),
    ):
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError(f"unexpected tokenizer or template: {path}")
    tokenizer = Tokenizer.from_file(str(args.tokenizer))
    template = Environment().from_string(args.template.read_text())
    data = args.data
    groups = defaultdict(dict)
    counts = Counter()
    for split in ("resolved", "unresolved"):
        for row in read(data / f"b2-held-{split}.jsonl.gz"):
            prompt = row["prompt"]
            encoding = tokenizer.encode(prompt, add_special_tokens=False)
            assert prompt.isascii()
            wrapped = template.render(messages=[{"role":"user", "content":prompt}],
                                      enable_thinking=False, add_generation_prompt=True, tools=None)
            length = len(tokenizer.encode(wrapped, add_special_tokens=False).ids) + 64
            groups[row["world_id"]][row["arm"]] = length
            counts.update(rows=1, fit_at_512=length <= 512)
            counts["max_with_64_reserve"] = max(counts["max_with_64_reserve"], length)
            mention, index, person = row["alias"][0] if row["alias"] else ("", 0, "")
            # The ASCII preview is a one-line stream for the native checker.
            # The native reader restores LF from literal tabs.
            escaped = json.dumps(prompt.replace("\n", "\t")).replace(r"\t", "\t")
            mode = "resolved" if row["projection"] == "resolved" else "projection"
            print(mode, row["id"], json.dumps(row["formal"]), row["answer"], escaped, row["question_end"],
                  len(row["statement_ends"]), *row["statement_ends"], json.dumps(mention), index,
                  json.dumps(person), *(end for _, end in encoding.offsets))
    for row in read(data / "held-key.jsonl.gz"):
        for completion in row["possible_records"]:
            print("completion", row["id"], json.dumps(completion["formal"]), completion["answer"])
    counts["equal_name_pair_lengths"] = sum(v["same_name_alias"] == v["distinct_person"] for v in groups.values())
    counts["equal_quartet_lengths"] = sum(len(set(v.values())) == 1 for v in groups.values())
    print(json.dumps(counts), file=sys.stderr)


if __name__ == "__main__":
    main()
