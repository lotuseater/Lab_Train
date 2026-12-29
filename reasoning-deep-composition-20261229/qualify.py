"""Report pinned native chat budgets and emit English B2 fixtures."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from panel import HERE, load


def quote(text):
    return json.dumps(text, ensure_ascii=False).replace(r"\n", r"\t")


def qualify(token, template):
    module = load("w72-tollens")
    tokenizer = Tokenizer.from_file(str(token))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    counts, swapped, distinct = defaultdict(Counter), defaultdict(list), defaultdict(set)
    for split in ("pilot", "confirmation"):
        prompts = {r["id"]: r["prompt"] for r in module.read(HERE / "data" / f"{split}-input.jsonl.gz")}
        for row in module.read(HERE / "data" / f"{split}-key.jsonl.gz"):
            wrapped = chat.render(messages=[dict(role="user", content=prompts[row["id"]])],
                                  add_generation_prompt=True, enable_thinking=False, tools=None)
            size = len(tokenizer.encode(wrapped, add_special_tokens=False).ids) + 64
            counts[row["language"]].update(rows=1, fits_1024=int(size <= 1024))
            counts[row["language"]]["max_context"] = max(counts[row["language"]]["max_context"], size)
            swapped[row["world_id"], row["language"]].append(size)
            distinct[split, row["depth"]].add(row["composition"])
        for row in module.read(HERE / "data" / f"{split}-english-oracle.jsonl.gz"):
            raw = tokenizer.encode(row["prompt"], add_special_tokens=False)
            positions = [0]
            for c in row["prompt"]:
                positions.append(positions[-1] + len(c.encode()))
            print(row["id"], quote(row["formal"]), row["answer"], quote(row["prompt"]),
                  row["question_end"], len(row["statement_ends"]), *row["statement_ends"],
                  *(positions[end] for _, end in raw.offsets))
    print(json.dumps(dict(context=counts, reserve=64, native_lab=module.LAB_REV, pairs=len(swapped),
                          length_matched_pairs=sum(len(p) == 2 and p[0] == p[1] for p in swapped.values()),
                          relation_compositions={f"{s}/{d}": len(v) for (s, d), v in distinct.items()},
                          tokenizer_sha256=module.sha(token), template_sha256=module.sha(template)),
                     sort_keys=True, indent=2), file=sys.stderr)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", type=Path, required=True)
    cli.add_argument("--template", type=Path, required=True)
    args = cli.parse_args()
    qualify(args.tokenizer, args.template)
