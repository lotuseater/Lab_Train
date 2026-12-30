"""Audit wrapped model prompts and actual gold continuation token lengths."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from jinja2 import Environment
from tokenizers import Tokenizer

from verify import load, require


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tokenizer", type=Path)
    cli.add_argument("template", type=Path)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "data")
    args = cli.parse_args()
    tokenizer = Tokenizer.from_file(str(args.tokenizer))
    template = Environment(trim_blocks=True, lstrip_blocks=True).from_string(
        args.template.read_text(encoding="utf-8")
    )
    prompts, keys = load(args.data)
    report = {}
    for prompt, key in zip(prompts, keys, strict=True):
        wrapped = template.render(
            messages=[{"role": "user", "content": prompt["prompt"]}],
            add_generation_prompt=True, enable_thinking=False,
        )
        prefix = tokenizer.encode(wrapped, add_special_tokens=False).ids
        full = tokenizer.encode(wrapped + key["answer"], add_special_tokens=False).ids
        require(full[:len(prefix)] == prefix, f"gold spans prompt boundary: {key['id']}")
        gold = len(full) - len(prefix)
        require(len(prefix) + 32 <= 256 and 0 < gold <= 32, f"insufficient context: {key['id']}")
        band = "0-9" if key["value"] < 10 else "10-19" if key["value"] < 20 else "20-63"
        tag = f'{key["lang"]}/{key["task"]}/{key["source"]}/{key["output"]}/{band}'
        stats = report.setdefault(tag, {"rows": 0, "max_prompt_tokens": 0, "gold_tokens": Counter()})
        stats["rows"] += 1
        stats["max_prompt_tokens"] = max(stats["max_prompt_tokens"], len(prefix))
        stats["gold_tokens"][gold] += 1
    pins = {name: hashlib.sha256(getattr(args, name).read_bytes()).hexdigest()
            for name in ("tokenizer", "template")}
    out = {"sha256": pins, "max_context": 256, "output_reserve": 32, "slices": report}
    print(json.dumps(out, indent=2, sort_keys=True))
