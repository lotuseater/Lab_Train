"""Audit full chat context without loading model weights."""
import argparse
import hashlib
import json
from pathlib import Path

from jinja2 import Environment
from tokenizers import Tokenizer

from verify import inputs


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
    prompts, keys = inputs(args.data)
    slices = {}
    for prompt, key in zip(prompts, keys, strict=True):
        full = template.render(
            messages=[{"role": "user", "content": prompt["context"] + "\n\n" + prompt["question"]}],
            add_generation_prompt=True, enable_thinking=False,
        )
        n = len(tokenizer.encode(full, add_special_tokens=False).ids)
        tag = f'{key["lang"]}/{key["versions"]}'
        stats = slices.setdefault(tag, {"rows": 0, "max_input": 0, "fits_768_with_reserve": 0})
        stats["rows"] += 1
        stats["max_input"] = max(stats["max_input"], n)
        stats["fits_768_with_reserve"] += n + 32 <= 768
    result = {
        "tokenizer_sha256": hashlib.sha256(args.tokenizer.read_bytes()).hexdigest(),
        "template_sha256": hashlib.sha256(args.template.read_bytes()).hexdigest(),
        "output_reserve": 32,
        "slices": slices,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
