"""Measure the fixed native compare set under pinned raw and chat tokenization."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import median

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, digest

TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
TEMPLATE_REV = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"


def audit(tokenizer_path, template_path):
    if digest(tokenizer_path.read_bytes()) != TOKENIZER_SHA:
        raise ValueError("wrong Qwen tokenizer")
    source = template_path.read_bytes()
    if digest(source) != TEMPLATE_SHA:
        raise ValueError("wrong Qwen chat template")
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    path = data / manifest["file"]
    if digest(path.read_bytes()) != manifest["sha256"]:
        raise ValueError("frozen native held file hash mismatch")
    t = Tokenizer.from_file(str(tokenizer_path))
    renderer = Environment(undefined=StrictUndefined).from_string(source.decode())
    cells = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for row in map(json.loads, stream):
            prompt = row["prompt"]
            raw = len(t.encode(prompt, add_special_tokens=False).ids)
            wrapped = renderer.render(
                messages=[{"role": "user", "content": prompt}],
                add_generation_prompt=True,
                enable_thinking=False,
                tools=None,
            )
            chat = len(t.encode(wrapped, add_special_tokens=False).ids)
            cells[f'{row["subject"]}/{row["length"]}'].append((raw, chat))
    counts = {}
    for key, sizes in cells.items():
        raw, chat = zip(*sizes, strict=True)
        counts[key] = {
            "rows": len(sizes),
            "raw_median": median(raw),
            "raw_max": max(raw),
            "chat_median": median(chat),
            "chat_max": max(chat),
            "chat_fit_512_reserve_64": sum(n + 64 <= 512 for n in chat),
            "chat_fit_768_reserve_64": sum(n + 64 <= 768 for n in chat),
        }
    return {
        "tokenizer_sha256": TOKENIZER_SHA,
        "template_sha256": TEMPLATE_SHA,
        "template_revision": TEMPLATE_REV,
        "rows": sum(c["rows"] for c in counts.values()),
        "context": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--template", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.tokenizer, args.template), indent=2, sort_keys=True))
