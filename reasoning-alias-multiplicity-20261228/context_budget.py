"""Audit the frozen panel under the same Qwen chat wrapper as #261."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, read, sha
from score import index

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
RESERVE = 64


def audit(tokenizer_path, template_path):
    if (
        sha(tokenizer_path.read_bytes()) != TOKENIZER_SHA
        or sha(template_path.read_bytes()) != TEMPLATE_SHA
    ):
        raise ValueError("toolchain digest mismatch")
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    for name, expected in manifest["files"].items():
        if sha((data / name).read_bytes()) != expected:
            raise ValueError(f"frozen export changed: {name}")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = Environment(undefined=StrictUndefined).from_string(
        template_path.read_text()
    )
    keys = index(read(data / "key.jsonl.gz"))
    metrics = defaultdict(Counter)
    for row in read(data / "input.jsonl.gz"):
        key = keys[row["id"]]
        prompt = template.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        n = len(tokenizer.encode(prompt, add_special_tokens=False).ids)
        worked = f"{key['amount']}\n{' '.join(key['support'])}"
        a = len(tokenizer.encode(worked, add_special_tokens=False).ids)
        if a >= RESERVE:
            raise ValueError("reference answer leaves no stop allowance")
        stats = metrics[f"{key['language']}/{key['fanout']}"]
        stats.update(
            rows=1,
            fits_576=n + RESERVE <= 576,
            fits_1024=n + RESERVE <= 1024,
            fits_2048=n + RESERVE <= 2048,
        )
        stats["max_prompt_plus_reserve"] = max(
            n + RESERVE, stats["max_prompt_plus_reserve"]
        )
        stats["max_reference_answer"] = max(a, stats["max_reference_answer"])
    return {
        "reserve_tokens": RESERVE,
        "template_sha256": TEMPLATE_SHA,
        "tokenizer_sha256": TOKENIZER_SHA,
        "by_language_fanout": metrics,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--chat-template", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(audit(args.tokenizer, args.chat_template), sort_keys=True, indent=2)
    )
