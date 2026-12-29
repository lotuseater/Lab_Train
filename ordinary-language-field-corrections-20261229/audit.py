"""Run the frozen CE overlap screen and count full held chat contexts."""

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE
from build import read

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"


def audit(external, base, tokenizer, template):
    pilot_root = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    spec = importlib.util.spec_from_file_location(
        "field_correction_pilot", pilot_root / "build.py"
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
    for folder in (
        "ordinary-language-retention-20261228",
        "ordinary-language-assignment-handoff-20261229",
        "ordinary-language-search-coverage-20261229",
        "reasoning-stopping-rules-20261229",
        "reasoning-shortfall-risk-20261229",
        "evaluation-code-retention-20261229",
        "ordinary-language-source-handoff-20261229",
        "reasoning-allocation-bounds-20261229",
        "reasoning-overlap-identification-20261229",
        "ordinary-language-exceptions-20261228",
        "ordinary-language-review-calibration-20261228",
        "reasoning-volunteer-assignment-20261229",
        "mixed-topic-27b/candidates/coverage-20261228",
    ):
        previous = HERE.parent / folder / "data"
        for name, pin in json.loads((previous / "MANIFEST.json").read_text())[
            "files"
        ].items():
            path = previous / name
            if pilot.digest(path) != (pin if isinstance(pin, str) else pin["sha256"]):
                raise ValueError(f"unexpected prior input {path}")
            prior[f"{folder}/{name}"] = path
    data = HERE / "data"
    for name, pin in json.loads((data / "MANIFEST.json").read_text())["files"].items():
        if pilot.digest(data / name) != pin:
            raise ValueError(f"unexpected development input {name}")
    held = data / "input.jsonl"
    index = pilot.HoldoutIndex({"ordinary-field-corrections": held})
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
    keys = {row["id"]: row for row in read(data / "key.jsonl")}
    contexts = {}
    pairs = {}
    for row in read(held):
        wrapped = render.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        tokens = len(qwen.encode(wrapped, add_special_tokens=False).ids) + 96
        if tokens > 512:
            raise ValueError("held context exceeds the 512-token budget")
        key = keys[row["id"]]
        language = key["language"]
        c = contexts.setdefault(language, Counter())
        c.update(rows=1, fits_at_512=1)
        c["max_with_96_reserve"] = max(c["max_with_96_reserve"], tokens)
        pairs.setdefault((key["group_id"], language), []).append(tokens)
    for (_, language), lengths in pairs.items():
        contexts[language].update(pairs=1, equal_pair_lengths=len(set(lengths)) == 1)
    return {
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
