"""Check held separation and complete supervision with the frozen CE tooling."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build import HERE


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def qualify(external, tokenizer, lab, json_include):
    candidate = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    pilot = load(candidate / "build.py", "second_draw_ce")
    native = load(candidate / "native_probe.py", "second_draw_native")
    config, sources = pilot.data_sources(external)
    if pilot.digest(tokenizer) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenizer")
    guards = {
        name: path
        for name, path in sources.items()
        if name not in pilot.PACK_TOPICS and name != "topics21"
    }
    for folder in (
        "reasoning-second-draw-20261228",
        "reasoning-conditional-joint-20261228",
        "reasoning-conditional-diagnostic-20261228",
        "reasoning-conditional-surface-order-20261228",
        "evaluation-attention-scale-20261228",
        "reasoning-proof-support-controls-20261228",
    ):
        release = HERE.parent / folder / "data"
        for name, entry in json.loads((release / "MANIFEST.json").read_text())[
            "files"
        ].items():
            if "train" in name:
                continue
            path = release / name
            expected = entry if isinstance(entry, str) else entry["sha256"]
            if pilot.digest(path) != expected:
                raise ValueError(f"wrong protected revision: {path}")
            guards[f"{folder}/{name}"] = path
    train = HERE / "data/train.jsonl.gz"
    manifest = json.loads((HERE / "data/MANIFEST.json").read_text())
    if pilot.digest(train) != manifest["files"][train.name]["sha256"]:
        raise ValueError("changed training input")
    index = pilot.HoldoutIndex(guards)
    rows = list(pilot.read(train))
    for row in rows:
        if overlap := index.collision(row):
            raise ValueError(f"train/held overlap on {row['id']}: {overlap}")
    qwen = pilot.Tokenizer.from_file(str(tokenizer))
    wanted, counts = [], {}
    for row, prompt, answer in pilot.tokenize(qwen, rows):
        if not pilot.TextBudget(prompt, answer).complete(512):
            raise ValueError(f"truncation on {row['id']}")
        wanted.append((row["id"], prompt, answer))
        c = counts.setdefault(row["language"], Counter())
        c.update(rows=1, supervised_tokens=answer)
        c["max_total"] = max(c["max_total"], prompt + answer)
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        reader = native.compile_probe(lab, json_include, scratch)
        tok_dir = scratch / "tokenizer"
        tok_dir.mkdir()
        (tok_dir / "tokenizer.json").symlink_to(tokenizer.resolve())
        layout = scratch / "layout.tsv"
        with layout.open("wb") as stream:
            subprocess.run(
                [reader, tok_dir, train, "layout"], stdout=stream, check=True
            )
        with layout.open() as stream:
            for line, (ident, p, a) in zip(stream, wanted, strict=True):
                row_id, np, na, keep_p, keep_a, _ = line.strip().split("\t")
                if (row_id, *map(int, (np, na, keep_p, keep_a))) != (ident, p, a, p, a):
                    raise ValueError(f"native layout mismatch: {ident}")
        layout_hash = pilot.digest(layout)
    return {
        "held_rows_screened": sum(index.counts.values()),
        "held_sources": index.counts,
        "collisions": 0,
        "train": counts,
        "native_revision": native.REVISION,
        "native_layout_sha256": layout_hash,
        "tokenizer_sha256": config["tokenizer_sha256"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "lab", "json-include"):
        cli.add_argument("--" + name, type=Path, required=True)
    a = cli.parse_args()
    print(
        json.dumps(
            qualify(a.external, a.tokenizer, a.lab, a.json_include),
            indent=2,
            sort_keys=True,
        )
    )
