"""Measure raw context and screen the new dev bank against named prior packs."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys
from build import HERE
from score import read


def audit(external, tokenizer_path, frozen):
    candidates = HERE.parent / "mixed-topic-27b/candidates"
    spec = importlib.util.spec_from_file_location(
        "signed_dev_ce", candidates / "ce-pilot-20261228/build.py"
    )
    pilot = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = pilot
    spec.loader.exec_module(pilot)
    config, prior = pilot.data_sources(external)
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenizer")
    folders = [
        candidates / name
        for name in ("coverage-20261228", "operand-development-20261228")
    ]
    folders.extend(
        HERE.parent / name
        for name in (
            "reasoning-conditional-joint-20261228",
            "reasoning-conditional-diagnostic-20261228",
            "reasoning-schedule-boundaries-20261228",
            "reasoning-signed-rendering-dev-20261228",
            "reasoning-quantified-polarity-dev-20261228",
            "reasoning-pack-feasibility-20261228",
            "reasoning-query-only-ledgers-20261228",
            "reasoning-alias-ledger-support-20261228",
            "reasoning-alias-slot-control-20261228",
            "reasoning-asof-ledger-versions-20261228",
            "ordinary-language-exceptions-20261228",
        )
    )
    for folder in folders:
        data = folder / "data"
        for name, pin in json.loads((data / "MANIFEST.json").read_text())[
            "files"
        ].items():
            path = data / name
            if pilot.digest(path) != (pin if isinstance(pin, str) else pin["sha256"]):
                raise ValueError(f"prior input changed: {name}")
            prior[f"{folder.name}/{name}"] = path
    data = HERE / "data"
    inputs = data / "dev-input.jsonl.gz"
    for name, pin in json.loads((data / "MANIFEST.json").read_text())["files"].items():
        if pilot.digest(data / name) != pin:
            raise ValueError("development input changed")
    if frozen is not None:
        pin = json.loads((candidates / "ce-pilot-20261228/CENSUS.json").read_text())[
            "files"
        ]["train.jsonl.gz"]
        if pilot.digest(frozen) != pin:
            raise ValueError("frozen CE base differs")
        prior["frozen-ce242"] = frozen
    guard = pilot.HoldoutIndex({"dev": inputs})
    checked = Counter()
    for name, path in prior.items():
        for i, row in enumerate(pilot.read(path), 1):
            checked[name] += 1
            candidate = {
                **row,
                "prompt": row.get("prompt", row.get("text", "")),
                "response": row.get("response", ""),
            }
            if not isinstance(candidate.get("id"), str):
                candidate["id"] = f"audit/{name}/{i}"
            if guard.collision(candidate):
                raise ValueError(f"overlap: {name}/{i}")
    rows, key = read(inputs), {r["id"]: r for r in read(data / "dev-key.jsonl.gz")}
    tok = pilot.Tokenizer.from_file(str(tokenizer_path))
    length, maxima = {}, Counter()
    for row, tokens in zip(
        rows,
        tok.encode_batch([r["prompt"] for r in rows], add_special_tokens=False),
        strict=True,
    ):
        k = key[row["id"]]
        lang = k["language"]
        length.setdefault((k["group_id"], lang, k["form"], k["target"]), []).append(
            len(tokens.ids)
        )
        maxima[lang] = max(maxima[lang], len(tokens.ids))
    equal = Counter()
    for (_, lang, form, _), sizes in length.items():
        equal[f"{lang}/{form}"] += len(set(sizes)) == 1
    return {
        "named_rows_checked": checked,
        "detected_collisions": 0,
        "max_raw_prompt": maxima,
        "length_matched_quartets": equal,
        "tokenizer_sha256": config["tokenizer_sha256"],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external", type=Path, required=True)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--frozen-base", type=Path, required=True)
    a = p.parse_args()
    print(
        json.dumps(
            audit(a.external, a.tokenizer, a.frozen_base), sort_keys=True, indent=2
        )
    )
