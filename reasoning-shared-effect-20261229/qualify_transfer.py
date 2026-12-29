"""Audit fresh prose/table pairs and the named replay and evaluation inputs."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from audit import SOURCE_REV, SOURCES, windows, words
from panel import HERE, read

PARENT_PATH = "reasoning-shared-effect-20261229/data/held-input.jsonl.gz"
PARENT_REV = "0aa675b6de27cd003f9a2b5d81d15fe63bd0e826"


def qualify(tokenizer_path, template_path):
    inputs = {r["id"]: r["prompt"] for r in read(HERE / "transfer/held-input.jsonl.gz")}
    keys = read(HERE / "transfer/held-key.jsonl.gz")
    world_ids = {r["world_id"] for r in keys}
    texts = {words(t) for t in inputs.values()}
    snippets = set().union(*(windows(t) for t in texts))
    revisions = {path: SOURCE_REV for path in SOURCES} | {PARENT_PATH: PARENT_REV}
    scans = {}
    for path, rev in revisions.items():
        raw = subprocess.check_output(["git", "show", f"{rev}:{path}"], cwd=HERE)
        counts = Counter()
        for row in map(json.loads, gzip.decompress(raw).splitlines()):
            counts.update(rows=1, ids=row.get("id") in inputs, groups=row.get("group_id") in world_ids)
            if isinstance(row.get("prompt"), str):
                text = words(row["prompt"])
                counts.update(text_rows=1, exact=text in texts, window_hits=bool(windows(text) & snippets))
        scans[path] = dict(counts, revision=rev, sha256=hashlib.sha256(raw).hexdigest())

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = Environment(undefined=StrictUndefined).from_string(template_path.read_text())
    swap_pairs, cells = defaultdict(list), defaultdict(list)
    for row in keys:
        wrapped = template.render(messages=[dict(role="user", content=inputs[row["id"]])],
                                  enable_thinking=False, tools=None, add_generation_prompt=True)
        size = len(tokenizer.encode(wrapped, add_special_tokens=False).ids) + 64
        swap_pairs[row["world_id"], row["language"], row["effect"], row["surface"]].append(size)
        cells[f"{row['language']}/{row['surface']}"].append(size)
    return dict(overlap=scans, reserve=64, max_context={k: max(v) for k, v in cells.items()},
                paired_swaps=len(swap_pairs), length_matched_swaps=sum(len(v) == 2 and v[0] == v[1]
                                                                   for v in swap_pairs.values()),
                tokenizer_sha256=hashlib.sha256(tokenizer_path.read_bytes()).hexdigest(),
                template_sha256=hashlib.sha256(template_path.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--template", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.tokenizer, args.template), sort_keys=True, indent=2))
