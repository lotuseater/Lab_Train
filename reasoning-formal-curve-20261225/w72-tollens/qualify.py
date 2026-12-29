"""Emit native pointer fixtures and record complete chat lengths."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, LAB_REV, read, sha

TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
CHAT_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"


def quoted(text):
    if "\r" in text or "\t" in text:
        raise ValueError("unexpected separator")
    return json.dumps(text, ensure_ascii=False).replace(r"\n", "\t")


def audit(data, tok, template, binding=False, dev=False):
    if sha(tok) != TOKENIZER_SHA or sha(template) != CHAT_SHA:
        raise ValueError("unexpected tokenizer or chat template")
    tokenizer = Tokenizer.from_file(str(tok))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    counts, held_sizes = {}, {}
    matched_context = Counter()
    quartet_lengths = defaultdict(list)
    splits = (("binding", "oracle-records.jsonl.gz"),) if binding else (
        ("train", "train.jsonl.gz"), ("held", "held-key.jsonl.gz"),
        ("path_control", "path-control-key.jsonl.gz"),
    )
    if dev:
        splits = (("dev", "dev.jsonl.gz"),)
    for split, filename in splits:
        rows = list(read(data / filename))
        c = counts.setdefault(split, Counter())
        for offset in range(0, len(rows), 128):
            group = rows[offset:offset+128]
            rendered = []
            for row in group:
                messages = [dict(role="user", content=row["prompt"])]
                if split in {"train", "dev"}:
                    messages.append(dict(role="assistant", content=row["answer"], tool_calls=[]))
                rendered.append(chat.render(messages=messages, enable_thinking=False, tools=None,
                                            add_generation_prompt=split not in {"train", "dev"}))
            raw = tokenizer.encode_batch([r["prompt"] for r in group], add_special_tokens=False)
            wrapped = tokenizer.encode_batch(rendered, add_special_tokens=False)
            for row, a, b in zip(group, raw, wrapped, strict=True):
                size = len(b.ids) + (64 if split not in {"train", "dev"} else 0)
                c.update(rows=1, fits_512=size <= 512)
                c["max_with_budget"] = max(c["max_with_budget"], size)
                if size > 512:
                    raise ValueError(f"512-token context exceeded: {row['id']}")
                if split == "held":
                    held_sizes[row["id"]] = size
                elif split == "path_control":
                    matched_context.update(pairs=1, equal_context=size == held_sizes[row["matched_denial_id"]])
                if binding:
                    quartet_lengths[row["world_id"]].append(size)
                byte_ends = [0]
                for char in row["prompt"]:
                    byte_ends.append(byte_ends[-1] + len(char.encode()))
                offsets = [byte_ends[end] for _, end in a.offsets]
                print(row["id"], quoted(row["formal"]), row["answer"], quoted(row["prompt"]),
                      row["question_end"], len(row["statement_ends"]), *row["statement_ends"], *offsets)
    if binding:
        matched_context = dict(quartets=len(quartet_lengths), equal_context=sum(
            len(lengths) == 4 and len(set(lengths)) == 1 for lengths in quartet_lengths.values()))
    print(json.dumps(dict(native_lab=LAB_REV, contexts=counts, held_reserve=64,
                          tokenizer_sha256=TOKENIZER_SHA,
                          **{"quartet_context" if binding else "path_control_context": matched_context},
                          template_sha256=CHAT_SHA), sort_keys=True, indent=2), file=sys.stderr)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", default=HERE / "data", type=Path)
    cli.add_argument("--tokenizer", required=True, type=Path)
    cli.add_argument("--template", required=True, type=Path)
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--binding", action="store_true")
    modes.add_argument("--dev", action="store_true")
    args = cli.parse_args()
    audit(args.data, args.tokenizer, args.template, args.binding, args.dev)
