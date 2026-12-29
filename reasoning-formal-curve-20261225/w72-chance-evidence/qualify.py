"""Emit native fixtures and audit pinned full chat lengths."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, read, sha

LAB_REV = "89c50110972c163b9ab4e28c0fdc8f192437fabc"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
CHAT_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"


def quoted(text):
    if "\t" in text or "\r" in text:
        raise ValueError("unexpected tab or carriage return")
    return json.dumps(text, ensure_ascii=False).replace(r"\n", "\t")


def audit(data, tok, template, dev=False):
    if sha(tok) != TOKENIZER_SHA or sha(template) != CHAT_SHA:
        raise ValueError("unexpected tokenizer or chat template")
    tokenizer = Tokenizer.from_file(str(tok))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    census = {}
    splits = (("dev", "dev.jsonl.gz"),) if dev else (("train", "train.jsonl.gz"), ("held", "held-key.jsonl.gz"))
    for split, filename in splits:
        items = list(read(data / filename))
        for start in range(0, len(items), 128):
            rows = items[start:start + 128]
            rendered = []
            for row in rows:
                messages = [dict(role="user", content=row["prompt"])]
                if split in {"train", "dev"}:
                    messages += [dict(role="assistant", content=row["answer"], tool_calls=[])]
                rendered.append(chat.render(messages=messages, enable_thinking=False, tools=None,
                                            add_generation_prompt=split == "held"))
            for r, enc in zip(rows, tokenizer.encode_batch(rendered, add_special_tokens=False), strict=True):
                size = len(enc.ids) + (64 if split == "held" else 0)
                counts = census.setdefault(f"{split}/{r['family']}", Counter())
                counts.update(rows=1, fits_512=size <= 512, fits_768=size <= 768)
                counts["max_with_budget"] = max(counts["max_with_budget"], size)
                if size > 768:
                    raise ValueError(f"768-token context exceeded: {r['id']}")
                print(r["id"], quoted(r["formal"]), quoted(r["answer"]), quoted(r["prompt"]))
    print(json.dumps(dict(native_lab=LAB_REV, contexts=census, tokenizer_sha256=TOKENIZER_SHA,
                          chat_sha256=CHAT_SHA, held_reserve=64), indent=2, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", default=HERE / "data", type=Path)
    cli.add_argument("--tokenizer", required=True, type=Path)
    cli.add_argument("--template", required=True, type=Path)
    cli.add_argument("--dev", action="store_true")
    args = cli.parse_args()
    audit(args.data, args.tokenizer, args.template, args.dev)
