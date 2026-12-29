"""Verify frozen CE separation and full, untruncated chat contexts."""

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
ANSWER_RESERVE = 128


def audit(external, base, tokenizer, template):
    pilot_root = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    spec = importlib.util.spec_from_file_location("ce242_dated_arithmetic", pilot_root / "build.py")
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    config, prior = pilot.data_sources(external)
    frozen = json.loads((pilot_root / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]
    if pilot.digest(base) != frozen or pilot.digest(tokenizer) != config["tokenizer_sha256"]:
        raise ValueError("unexpected CE or tokenizer")
    if hashlib.sha256(template.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise ValueError("unexpected template")
    prior["ce242"] = base
    for name in ("asof-ledger-versions-20261228", "scope-reinstatement-20261228",
                 "dated-binding-20261229", "proof-by-cases-20261229"):
        parent = HERE.parent / f"reasoning-{name}" / "data"
        for path in sorted(parent.glob("*.jsonl.gz")):
            if "key" not in path.name:
                prior[f"{name}/{path.name}"] = path
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    for name, entry in manifest["files"].items():
        if pilot.digest(data / name) != entry["sha256"]:
            raise ValueError(f"unexpected new payload {name}")
    held = data / "held-input.jsonl.gz"
    indexes = {
        "held": pilot.HoldoutIndex({"dated-arithmetic-held": held}),
        "train": pilot.HoldoutIndex({"dated-arithmetic-train": data / "train.jsonl.gz"}),
    }
    counts = {}
    for name, path in prior.items():
        count = 0
        for count, row in enumerate(pilot.read(path), 1):
            ident = row.get("id")
            item = dict(row, id=ident if isinstance(ident, str) else f"{name}/{count}",
                        prompt=row.get("prompt", row.get("text", "")), response=row.get("response", ""))
            if indexes["held"].collision(item):
                raise ValueError(f"held overlap with {name}:{count}")
        counts[name] = count
    for row in read(held):
        if indexes["train"].collision(dict(row, response="")):
            raise ValueError(f"train/held overlap at {row['id']}")

    qwen = Tokenizer.from_file(str(tokenizer))
    chat = Environment(undefined=StrictUndefined).from_string(template.read_text())
    contexts = {}
    for split, path in (("train", data / "train.jsonl.gz"), ("held", held)):
        rows = read(path)
        for start in range(0, len(rows), 256):
            batch = rows[start:start+256]
            wrapped = []
            for row in batch:
                messages = [dict(role="user", content=row["prompt"])]
                if split == "train":
                    messages.append(dict(role="assistant", content=row["response"], tool_calls=[]))
                wrapped.append(chat.render(messages=messages, tools=None, enable_thinking=False,
                                           add_generation_prompt=split == "held"))
            lengths = qwen.encode_batch(wrapped, add_special_tokens=False)
            for row, enc in zip(batch, lengths, strict=True):
                lang = row["id"].split("/")[3]
                count = contexts.setdefault(f"{split}/{lang}", Counter())
                size = len(enc.ids) + (ANSWER_RESERVE if split == "held" else 0)
                count.update(rows=1, fits_1024=size <= 1024, fits_768=size <= 768,
                             fits_512=size <= 512)
                count["max_context"] = max(count["max_context"], size)
                if size > 1024:
                    raise ValueError(f"incomplete 1024-token context: {row['id']}")
    return dict(checked_prior_rows=counts, total_prior_rows=sum(counts.values()),
                prior_sha256={name: pilot.digest(path) for name, path in prior.items()},
                train_held_collisions=0, prior_held_collisions=0, contexts=contexts,
                held_answer_reserve=ANSWER_RESERVE, tokenizer_sha256=config["tokenizer_sha256"],
                template_sha256=TEMPLATE_SHA)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "base", "tokenizer", "template"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.external, args.base, args.tokenizer, args.template),
                     indent=2, sort_keys=True))
