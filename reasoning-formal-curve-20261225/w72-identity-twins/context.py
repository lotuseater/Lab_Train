"""Validate chat token parity against the pinned evaluation wrapper."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, TOKENIZER_SHA, rows, sha

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
RESERVE = 64


def context(tokenizer_path, template_path, data):
    if sha(tokenizer_path) != TOKENIZER_SHA or sha(template_path) != TEMPLATE_SHA:
        raise ValueError(
            "tokenizer or chat template differs from the qualification pin"
        )
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    chat = Environment(undefined=StrictUndefined).from_string(template_path.read_text())
    keys = {k["id"]: k for k in rows(data / "held-key.jsonl.gz")}
    worlds, labels = defaultdict(list), defaultdict(Counter)
    counts = Counter()
    for r in rows(data / "held-input.jsonl.gz"):
        k = keys[r["id"]]
        prompt = chat.render(
            messages=[{"role": "user", "content": r["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        size = len(tokenizer.encode(prompt, add_special_tokens=False).ids) + RESERVE
        worlds[k["world_id"]].append(size)
        answer = k["answer"]
        label = (
            "integer" if k["subject"] == "counts" and answer != "unknown" else answer
        )
        labels[k["subject"] + "/" + k["arm"]][label] += 1
        counts.update(rows=1, fit_at_512=size <= 512)
        counts["maximum_with_reserve"] = max(counts["maximum_with_reserve"], size)
    counts["equal_chat_token_length_quartets"] = sum(
        len(v) == 4 and len(set(v)) == 1 for v in worlds.values()
    )
    if counts["equal_chat_token_length_quartets"] != len(worlds):
        raise ValueError("the pinned chat template does not preserve quartet length")
    return {
        "chat_template_sha256": TEMPLATE_SHA,
        "reserve": RESERVE,
        "contexts": counts,
        "labels": labels,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", type=Path, required=True)
    cli.add_argument("--template", type=Path, required=True)
    cli.add_argument("--data", type=Path, default=HERE / "data")
    args = cli.parse_args()
    print(
        json.dumps(
            context(args.tokenizer, args.template, args.data), indent=2, sort_keys=True
        )
    )
