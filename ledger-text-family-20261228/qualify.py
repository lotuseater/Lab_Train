"""Audit whole-ledger text budgets with the pinned native Stage C reader."""

import argparse
from collections import Counter, defaultdict
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build import HERE, ROOT, digest, read
from jinja2 import Environment, StrictUndefined

PILOT = ROOT / "mixed-topic-27b/candidates/ce-pilot-20261228"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def audit(tokenizer_path, template_path, lab, include):
    if (
        digest(tokenizer_path.read_bytes()) != TOKENIZER_SHA
        or digest(template_path.read_bytes()) != TEMPLATE_SHA
    ):
        raise ValueError("wrong tokenizer or template")
    pilot = load(PILOT / "build.py", "ledger_pilot")
    native = load(PILOT / "native_probe.py", "ledger_probe")
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    for name, expected in manifest["files"].items():
        if digest((data / name).read_bytes()) != expected["sha256"]:
            raise ValueError(f"wrong packaged bytes: {name}")
    train = read(data / "train.jsonl.gz")
    guard = pilot.HoldoutIndex(
        {"held": data / "held-input.jsonl.gz", "key": data / "held-key.jsonl.gz"}
    )
    collisions = Counter()
    for row in train:
        if kind := guard.collision(row):
            collisions[f"{kind}/{row['source_family']}"] += 1
    if collisions:
        raise ValueError(f"cross-source held collision checks: {dict(collisions)}")

    tokenizer = pilot.Tokenizer.from_file(str(tokenizer_path))
    rows = []
    budgets = defaultdict(Counter)
    for row, prompt, response in pilot.tokenize(tokenizer, train):
        b = pilot.TextBudget(prompt, response)
        if not b.complete(512):
            raise ValueError(f"truncated row at 512: {row['id']}")
        rows.append((row["id"], prompt, response))
        for key in ("all", row["language"], row["source_family"]):
            budgets[key].update(
                rows=1,
                supervised_tokens=response,
                complete_at_384=b.complete(384),
                complete_at_512=1,
            )
            budgets[key]["max_tokens"] = max(
                budgets[key]["max_tokens"], prompt + response
            )
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        binary = native.compile_probe(lab, include, directory)
        token_dir = directory / "tokenizer"
        token_dir.mkdir()
        (token_dir / "tokenizer.json").symlink_to(tokenizer_path.resolve())
        trace = directory / "native.tsv"
        with trace.open("wb") as stream:
            subprocess.run(
                [binary, token_dir, data / "train.jsonl.gz", "layout"],
                stdout=stream,
                check=True,
            )
        with trace.open() as stream:
            for line, (rid, p, a) in zip(stream, rows, strict=True):
                ident, *values, statements = line.strip().split("\t")
                if (ident, *map(int, values)) != (
                    rid,
                    p,
                    a,
                    p,
                    a,
                ) or not statements.isdigit():
                    raise ValueError(f"native layout mismatch: {rid}")
        native_sha = digest(trace.read_bytes())

    template = Environment(undefined=StrictUndefined).from_string(
        template_path.read_text()
    )
    keys = {k["id"]: k for k in read(data / "held-key.jsonl.gz")}
    held = defaultdict(Counter)
    for row in read(data / "held-input.jsonl.gz"):
        key = keys[row["id"]]
        wrapped = template.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        n = len(tokenizer.encode(wrapped, add_special_tokens=False).ids) + 64
        for k in ("all", key["language"], key["source_family"]):
            held[k].update(rows=1, fits_512=n <= 512, fits_576=n <= 576)
            held[k]["max_chat_with_64"] = max(held[k]["max_chat_with_64"], n)
    return {
        "tokenizer_sha256": TOKENIZER_SHA,
        "template_sha256": TEMPLATE_SHA,
        "native_revision": native.REVISION,
        "native_layout_sha256": native_sha,
        "train_held_lexical_id_group_collisions": 0,
        "train": budgets,
        "held_prompt_with_64_output_reserve": held,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("tokenizer", "chat-template", "lab", "json-include"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    result = audit(a.tokenizer, a.chat_template, a.lab, a.json_include)
    print(json.dumps(result, sort_keys=True, indent=2))
