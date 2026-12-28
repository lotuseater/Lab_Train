"""Check fixed development prompts against protected banks and 9B context."""

import argparse
from collections import Counter
import json
from pathlib import Path

from build import HERE, OLD, load_module
from score import read


def audit(external, tokenizer_path, base):
    pilot = load_module(HERE.parent / "ce-pilot-20261228" / "build.py", "pilot_for_dev")
    config, inputs = pilot.data_sources(external)
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenizer")
    if pilot.digest(base) != json.loads((pilot.HERE / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]:
        raise ValueError("wrong frozen pilot")
    released = json.loads((OLD / "data/MANIFEST.json").read_text())["files"]
    banks = {"frozen-pilot": base, **{f"coverage/{name}": OLD / "data" / name for name in released}}
    for name, record in released.items():
        if pilot.digest(banks[f"coverage/{name}"]) != record["sha256"]:
            raise ValueError(f"changed coverage file: {name}")
    banks.update(inputs)
    data = HERE / "data"
    manifest_path = data / "MANIFEST.json"
    manifest = manifest_path.read_bytes()
    def check_dev():
        if manifest != manifest_path.read_bytes() or any(
                pilot.digest(data / name) != expected for name, expected in json.loads(manifest)["files"].items()):
            raise ValueError("development files changed")
    check_dev()
    dev = data / "dev-input.jsonl.gz"
    guarded = pilot.HoldoutIndex({"development": dev})
    collisions = Counter()
    checked = {}
    for bank, path in banks.items():
        count = 0
        for row in pilot.read(path):
            count += 1
            if not isinstance(row.get("id"), str):
                row["id"] = f"audit-{bank}-{count}"
            seen = guarded.collision({**row, "prompt": row.get("prompt", row.get("text", "")),
                                      "response": row.get("response", "")})
            if seen:
                collisions[f"{bank}/{seen}"] += 1
        checked[bank] = count

    keys = {r["id"]: r for r in read(HERE / "data/dev-key.jsonl.gz")}
    rows = read(dev)
    token = pilot.Tokenizer.from_file(str(tokenizer_path))
    lengths = token.encode_batch([r["prompt"] for r in rows], add_special_tokens=False)
    maximum = Counter()
    by_depth = Counter()
    grids = {}
    for row, encoded in zip(rows, lengths, strict=True):
        key = keys[row["id"]]
        lang = key["language"]
        maximum[lang] = max(maximum[lang], len(encoded.ids))
        by_depth[str(key["depth"])] += 1
        grids[key["group_id"], lang, *key["cell"]] = len(encoded.ids)
    pair_lengths = Counter()
    for (group, lang, branch, fact, swap, sign), length in grids.items():
        if swap == 0:
            pair_lengths[f"operand/{lang}"] += length == grids[group, lang, branch, fact, 1, sign]
        if branch == 0:
            pair_lengths[f"branch/{lang}"] += length == grids[group, lang, 1, fact, swap, sign]
    check_dev()
    return {"guard": "exact ID/group, normalized exact text, distinctive 5/13-word windows from #242",
            "named_rows_checked": checked, "collisions": collisions,
            "raw_prompt_tokens_max": maximum, "counts_by_proof_depth": by_depth,
            "pairs_with_identical_raw_prompt_length": pair_lengths,
            "tokenizer_sha256": config["tokenizer_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "base"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = audit(args.external, args.tokenizer, args.base)
    print(json.dumps(report, indent=2, sort_keys=True))
    if report["collisions"]:
        raise SystemExit(1)
