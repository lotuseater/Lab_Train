"""Verify held lineage, frozen-pool overlap and two inference budgets."""

import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
from statistics import median

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE
from score import read

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
TEMPLATE_REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
DIRECTION = HERE.parent / "reasoning-conditional-direction-20261228"
PROTECTED_SHARED_SHA = (
    "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8"
)


def audit(external, tokenizer_path, base, template_path):
    pilot_path = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    spec = importlib.util.spec_from_file_location(
        "attention_pilot_screen", pilot_path / "build.py"
    )
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    config, sources = pilot.data_sources(external)
    pins = json.loads((pilot_path / "CENSUS.json").read_text())["files"]
    if pilot.digest(base) != pins["train.jsonl.gz"]:
        raise ValueError("wrong frozen CE #242 release")
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong Qwen tokenizer")
    source = template_path.read_bytes()
    if hashlib.sha256(source).hexdigest() != TEMPLATE_SHA:
        raise ValueError("wrong Qwen chat template")

    data = HERE / "data"
    files = json.loads((data / "MANIFEST.json").read_text())["files"]
    for name, entry in files.items():
        if pilot.digest(data / name) != entry["sha256"]:
            raise ValueError(f"held artifact hash mismatch: {name}")
    guarded = {"attention-held": data / "held-input.jsonl.gz"}
    bank = pilot.HoldoutIndex(guarded)
    prior = {"frozen-ce242": base, **sources}
    for folder in (
        DIRECTION,
        HERE.parent / "reasoning-qa-polarity-scope-20261228",
        HERE.parent / "reasoning-rule-scope-language-20261228",
    ):
        files = json.loads((folder / "data" / "MANIFEST.json").read_text())["files"]
        for name, entry in files.items():
            candidate = folder / "data" / name
            expected = entry if isinstance(entry, str) else entry["sha256"]
            if pilot.digest(candidate) != expected:
                raise ValueError(f"prior artifact hash mismatch: {name}")
            prior[f"{folder.name}/{name}"] = candidate
    shared = HERE.parent / "reasoning-formal-curve-20261225/w24g-f/held_all.jsonl.gz"
    if pilot.digest(shared) != PROTECTED_SHARED_SHA:
        raise ValueError("shared formal held file changed")
    prior["w24g-f-and-o4-shared-held"] = shared
    scanned = {}
    for name, path in prior.items():
        count = 0
        for count, row in enumerate(pilot.read(path), start=1):
            ident = row.get("id")
            if not isinstance(ident, str):
                ident = f"{name}/{count}"
            test = {
                **row,
                "id": ident,
                "prompt": row.get("prompt", row.get("text", "")),
                "response": row.get("response", ""),
            }
            if bank.collision(test):
                raise ValueError(f"held overlap in {name} row {count}")
        scanned[name] = count

    inputs, keys = read(guarded["attention-held"]), read(data / "held-key.jsonl.gz")
    if inputs.keys() != keys.keys():
        raise ValueError("held keys do not match inputs")
    renderer = Environment(undefined=StrictUndefined).from_string(source.decode())
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    grouped = defaultdict(list)
    for ident, row in inputs.items():
        rendered = renderer.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        size = len(tokenizer.encode(rendered, add_special_tokens=False).ids)
        key = keys[ident]
        grouped[f"{key['language']}/{key['length']}"].append(size)
        grouped[f"{key['family']}/{key['language']}/{key['length']}"].append(size)
    budget = {}
    for group, sizes in grouped.items():
        budget[group] = {
            "rows": len(sizes),
            "min_chat": min(sizes),
            "median_chat": median(sizes),
            "max_chat": max(sizes),
            "fits_512_with_64": sum(n + 64 <= 512 for n in sizes),
            "fits_768_with_64": sum(n + 64 <= 768 for n in sizes),
        }
    return {
        "prior_rows": scanned,
        "collisions": 0,
        "chat_context": budget,
        "tokenizer_sha256": config["tokenizer_sha256"],
        "template_sha256": TEMPLATE_SHA,
        "template_revision": TEMPLATE_REVISION,
        "frozen_base_sha256": pins["train.jsonl.gz"],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "base", "template"):
        cli.add_argument("--" + name, type=Path, required=True)
    args = cli.parse_args()
    print(
        json.dumps(
            audit(args.external, args.tokenizer, args.base, args.template),
            sort_keys=True,
            indent=2,
        )
    )
