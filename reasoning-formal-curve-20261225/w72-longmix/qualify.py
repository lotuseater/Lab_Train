"""Emit native fixtures and record exact Qwen context sizes for longmix."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, load


def quoted(text):
    return json.dumps(text, ensure_ascii=False).replace(r"\n", r"\t")


def qualify(token, template):
    module = load("w72-tollens")
    tok = Tokenizer.from_file(str(token))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    cells = defaultdict(Counter)
    for category, path in (
        ("train-long", "train-long.jsonl.gz"),
        ("long2/en", "long2.jsonl.gz"),
        ("long2/uk", "long2-uk-input.jsonl.gz"),
    ):
        rows = list(module.read(HERE / "data" / path))
        if category == "long2/uk":
            ukrainian_keys = {r["id"]: r for r in module.read(HERE / "data/long2-uk-key.jsonl.gz")}
        for offset in range(0, len(rows), 128):
            batch = rows[offset:offset+128]
            wrapped = []
            for r in batch:
                messages = [dict(role="user", content=r["prompt"])]
                if category == "train-long":
                    messages.append(dict(role="assistant", content=r["answer"], tool_calls=[]))
                wrapped.append(chat.render(messages=messages, enable_thinking=False, tools=None,
                                            add_generation_prompt=category != "train-long"))
            for r, enc in zip(batch, tok.encode_batch(wrapped, add_special_tokens=False), strict=True):
                subject = ukrainian_keys[r["id"]]["subject"] if category == "long2/uk" else r["subject"]
                size = len(enc.ids) + (64 if category != "train-long" else 0)
                cell = cells[f"{category}/{subject}"]
                cell.update(rows=1, fits_512=int(size <= 512), fits_1024=int(size <= 1024))
                cell["max_with_budget"] = max(cell["max_with_budget"], size)
                if category == "long2/uk":
                    continue
                raw = tok.encode(r["prompt"], add_special_tokens=False)
                ends = [0]
                for char in r["prompt"]:
                    ends.append(ends[-1] + len(char.encode()))
                print(r["id"], quoted(r["formal"]), quoted(r["answer"]), quoted(r["prompt"]),
                      r["question_end"], len(r["statement_ends"]), *r["statement_ends"],
                      *(ends[end] for _, end in raw.offsets))
    print(json.dumps(dict(contexts=cells, held_reserve=64, native_lab=module.LAB_REV,
                          tokenizer_sha256=module.sha(token), template_sha256=module.sha(template)),
                     indent=2, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--template", required=True, type=Path)
    args = parser.parse_args()
    qualify(args.tokenizer, args.template)
