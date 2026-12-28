"""Run the pinned candidate screen and measure held context and direction pairs."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import hashlib

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE
from score import read

PRIOR = HERE.parent / "reasoning-qa-polarity-scope-20261228"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def measure(tokenizer_path, template_path):
    template_revision = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
    template_sha = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
    source = template_path.read_bytes()
    if hashlib.sha256(source).hexdigest() != template_sha:
        raise ValueError("wrong chat template")
    source = source.decode()
    template = Environment(undefined=StrictUndefined).from_string(source)
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    data = HERE / "data"
    keys = {row["id"]: row for row in read(data / "held-key.jsonl.gz")}
    results = {"en": Counter(), "uk": Counter()}
    for row in read(data / "held-input.jsonl.gz"):
        rendered = template.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        n = len(tokenizer.encode(rendered, add_special_tokens=False).ids) + 64
        stats = results[keys[row["id"]]["language"]]
        stats.update(rows=1, fits_at_512=n <= 512)
        stats["max_with_64_reserve"] = max(n, stats["max_with_64_reserve"])
    return {
        "language": results,
        "template_sha256": template_sha,
        "template_revision": template_revision,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "external",
        "tokenizer",
        "base",
        "lab",
        "json-include",
        "chat-template",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    previous = load(PRIOR / "qualify.py", "registry_qualification")
    frozen_formal = HERE.parent / "reasoning-formal-curve-20261225"
    common_held = "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8"
    for bank in ("w24g-f", "w24g-o4"):
        common_path = frozen_formal / bank / "held_all.jsonl.gz"
        if hashlib.sha256(common_path.read_bytes()).hexdigest() != common_held:
            raise ValueError(f"unexpected held file for {bank}")
    report = previous.qualify(
        args.external,
        args.tokenizer,
        args.base,
        args.lab,
        args.json_include,
        data=HERE / "data",
        extra_prior_roots=(PRIOR,),
        extra_protected={"w24g-f-and-o4-shared-held": common_path},
        pair_identity=("complement", "none"),
    )
    report["held_direction_pairs_match_raw_length"] = report.pop(
        "held_polarity_pairs_match_raw_length"
    )
    report["w24g_f_and_o4_shared_held_sha256"] = common_held
    report["held_chat"] = measure(args.tokenizer, args.chat_template)
    print(json.dumps(report, sort_keys=True, indent=2))
