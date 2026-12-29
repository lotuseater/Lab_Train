"""Check the full-context budget of the crossed held restoration extension."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from audit import TEMPLATE_SHA, ANSWER_RESERVE
from panel import HERE, read

TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"


def qualify(tokenizer_path, template, data):
    if hashlib.sha256(tokenizer_path.read_bytes()).hexdigest() != TOKENIZER_SHA:
        raise ValueError("unexpected tokenizer")
    if hashlib.sha256(template.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise ValueError("unexpected template")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    path = data / "held-input.jsonl.gz"
    source = read(path)
    cells = {}
    for start in range(0, len(source), 256):
        group = source[start:start+256]
        contexts = [chat.render(messages=[dict(role="user", content=r["prompt"])],
                                add_generation_prompt=True, tools=None, enable_thinking=False) for r in group]
        for row, encoding in zip(group, tokenizer.encode_batch(contexts, add_special_tokens=False), strict=True):
            _, _, lang, _, _, load, _ = row["id"].split("/")
            size = len(encoding.ids) + ANSWER_RESERVE
            counter = cells.setdefault(f"{lang}/{load}", Counter())
            counter.update(rows=1, fits_1024=size <= 1024, fits_1536=size <= 1536)
            counter["max_with_reserve"] = max(counter["max_with_reserve"], size)
            if size > 1536:
                raise ValueError(f"1536-token context exceeded: {row['id']}")
    return dict(cells=cells, tokenizer_sha256=TOKENIZER_SHA, chat_template_sha256=TEMPLATE_SHA,
                input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                response_reserve=ANSWER_RESERVE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--data", default=HERE / "restoration", type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.tokenizer, args.template, args.data), sort_keys=True, indent=2))
