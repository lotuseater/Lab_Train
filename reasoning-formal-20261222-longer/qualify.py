"""Emit native fixtures and measure pinned Qwen chat lengths."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, digest


def quoted(text):
    return json.dumps(text, ensure_ascii=False).replace(r"\n", r"\t")


def run(tokenizer, template):
    tok = Tokenizer.from_file(str(tokenizer))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    contexts = defaultdict(Counter)
    for split, file in (("train-long", "train-long.jsonl.gz"), ("longer", "longer.jsonl.gz")):
        with gzip.open(HERE / "data" / file, "rt", encoding="utf-8") as stream:
            rows = list(map(json.loads, stream))
        for offset in range(0, len(rows), 128):
            batch = rows[offset:offset+128]
            prompts = []
            for r in batch:
                messages = [dict(role="user", content=r["prompt"])]
                if split == "train-long":
                    messages.append(dict(role="assistant", content=r["answer"], tool_calls=[]))
                prompts.append(chat.render(messages=messages, enable_thinking=False, tools=None,
                                           add_generation_prompt=split == "longer"))
            for r, chat_tokens in zip(batch, tok.encode_batch(prompts, add_special_tokens=False), strict=True):
                length = len(chat_tokens.ids) + (64 if split == "longer" else 0)
                cell = contexts[f"{split}/{r['subject']}"]
                cell.update(rows=1, fits_512=int(length <= 512), fits_1024=int(length <= 1024))
                cell["max_with_budget"] = max(cell["max_with_budget"], length)
                raw = tok.encode(r["prompt"], add_special_tokens=False)
                ends = [0]
                for char in r["prompt"]:
                    ends.append(ends[-1] + len(char.encode()))
                print(r["id"], quoted(r["formal"]), quoted(r["answer"]), quoted(r["prompt"]),
                      r["question_end"], len(r["statement_ends"]), *r["statement_ends"],
                      *(ends[end] for _, end in raw.offsets))
    print(json.dumps(dict(contexts=contexts, held_reserve=64,
                          tokenizer_sha256=digest(tokenizer.read_bytes()),
                          template_sha256=digest(template.read_bytes())), indent=2, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", type=Path, required=True)
    cli.add_argument("--template", type=Path, required=True)
    args = cli.parse_args()
    run(args.tokenizer, args.template)
