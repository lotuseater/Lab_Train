"""Run the frozen CE overlap screen and count full held chat contexts."""

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from panel import HERE, read

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"


def audit(external, base, tokenizer, template):
    pilot_root = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    spec = importlib.util.spec_from_file_location(
        "inverse_mixtures_pilot", pilot_root / "build.py"
    )
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    config, prior = pilot.data_sources(external)
    census = json.loads((pilot_root / "CENSUS.json").read_text())
    ce_pin = census["files"]["train.jsonl.gz"]
    if (
        pilot.digest(base) != ce_pin
        or pilot.digest(tokenizer) != config["tokenizer_sha256"]
    ):
        raise ValueError("unexpected frozen CE or tokenizer input")
    source = template.read_bytes()
    if hashlib.sha256(source).hexdigest() != TEMPLATE_SHA:
        raise ValueError("unexpected chat template")
    prior["ce242"] = base
    for folder, names in {
        "reasoning-volunteer-assignment-20261229": ("held-input",),
        "ordinary-language-source-handoff-20261229": ("input",),
        "reasoning-second-draw-20261228": ("held-input",),
        "reasoning-weighted-rates-20261229": ("held-input",),
        "reasoning-allocation-bounds-20261229": ("held-input",),
        "reasoning-overlap-identification-20261229": ("held-input",),
        "reasoning-conditional-joint-20261228": ("held-input", "train"),
        "reasoning-proof-support-controls-20261228": ("held-input",),
        "evaluation-attention-scale-20261228": ("held-input",),
        "evaluation-attention-formal-20261228": ("held_all",),
    }.items():
        for name in names:
            prior[f"{folder}/{name}"] = (
                HERE.parent
                / folder
                / "data"
                / (f"{name}.jsonl" if name == "input" else f"{name}.jsonl.gz")
            )
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())["files"]
    for name, entry in manifest.items():
        if pilot.digest(data / name) != entry["sha256"]:
            raise ValueError(f"unexpected held input {name}")
    held = data / "held-input.jsonl.gz"
    index = pilot.HoldoutIndex(
        {"inverse-held": held, "inverse-train": data / "train.jsonl.gz"}
    )
    held_index = pilot.HoldoutIndex({"inverse-held": held})
    train = read(data / "train.jsonl.gz")
    if any(held_index.collision(row) for row in train):
        raise ValueError("train/held lexical overlap")
    screened = {}
    for name, path in prior.items():
        count = 0
        for count, row in enumerate(pilot.read(path), start=1):
            ident = row.get("id")
            if not isinstance(ident, str):
                ident = f"{name}/{count}"
            comparison = {
                **row,
                "id": ident,
                "prompt": row.get("prompt", row.get("text", "")),
                "response": row.get("response", ""),
            }
            if index.collision(comparison):
                raise ValueError(f"held overlap with {name} row {count}")
        screened[name] = count
    qwen = Tokenizer.from_file(str(tokenizer))
    render = Environment(undefined=StrictUndefined).from_string(source.decode())
    keys = {row["id"]: row for row in read(data / "held-key.jsonl.gz")}
    contexts = {}
    pairs = {}
    for row in read(held):
        wrapped = render.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        tokens = len(qwen.encode(wrapped, add_special_tokens=False).ids) + 64
        if tokens > 512:
            raise ValueError("held context exceeds the 512-token budget")
        key = keys[row["id"]]
        language = key["language"]
        c = contexts.setdefault(language, Counter())
        c.update(rows=1, fits_at_512=1)
        c["max_with_64_reserve"] = max(c["max_with_64_reserve"], tokens)
        pairs.setdefault((key["group_id"], language), []).append(tokens)
    for (_, language), lengths in pairs.items():
        contexts[language].update(pairs=1, equal_pair_lengths=len(set(lengths)) == 1)
    train_contexts = {}
    for row in train:
        user = {"role": "user", "content": row["prompt"]}
        assistant = {"role": "assistant", "content": row["response"], "tool_calls": []}
        wrapped = render.render(
            messages=[user, assistant],
            add_generation_prompt=False,
            enable_thinking=False,
            tools=None,
        )
        tokens = len(qwen.encode(wrapped, add_special_tokens=False).ids)
        c = train_contexts.setdefault(row["language"], Counter())
        c.update(rows=1, fits_at_512=tokens <= 512)
        c["max_full_tokens"] = max(c["max_full_tokens"], tokens)
        if tokens > 512:
            raise ValueError("full train chat exceeds 512")
    return {
        "train_contexts": train_contexts,
        "screened_prior_rows": screened,
        "total_prior_rows": sum(screened.values()),
        "prior_sha256": {
            name: pilot.digest(path) for name, path in sorted(prior.items())
        },
        "collisions": 0,
        "contexts": contexts,
        "ce242_sha256": ce_pin,
        "template_sha256": TEMPLATE_SHA,
        "tokenizer_sha256": config["tokenizer_sha256"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "base", "tokenizer", "template"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            audit(args.external, args.base, args.tokenizer, args.template),
            indent=2,
            sort_keys=True,
        )
    )
