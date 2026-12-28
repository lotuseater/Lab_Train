"""Audit both split directions and check the CE text with the pinned Stage C reader."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CANDIDATES = HERE.parent / "mixed-topic-27b/candidates"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def qualify(
    external,
    tokenizer_path,
    base,
    lab,
    json_include,
    *,
    data=None,
    extra_prior_roots=(),
    extra_protected=None,
    pair_identity=("swap", "target"),
):
    pilot_dir = CANDIDATES / "ce-pilot-20261228"
    pilot = load(pilot_dir / "build.py", "joint_pilot_build")
    native = load(pilot_dir / "native_probe.py", "joint_pilot_probe")
    config, sources = pilot.data_sources(external)
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenization file")
    base_hash = json.loads((pilot_dir / "CENSUS.json").read_text())["files"][
        "train.jsonl.gz"
    ]
    if pilot.digest(base) != base_hash:
        raise ValueError("wrong #242 materialized release")
    data = HERE / "data" if data is None else data
    manifest = json.loads((data / "MANIFEST.json").read_text())
    guards = {
        name: path
        for name, path in sources.items()
        if name not in pilot.PACK_TOPICS and name != "topics21"
    }
    guards.update(extra_protected or {})
    named = {"frozen-ce242": base, **sources, **(extra_protected or {})}
    previous_roots = (
        CANDIDATES / "coverage-20261228",
        CANDIDATES / "operand-development-20261228",
        HERE.parent / "reasoning-conditional-joint-20261228",
        HERE.parent / "reasoning-conditional-diagnostic-20261228",
        HERE.parent / "ordinary-language-review-calibration-20261228",
        HERE.parent / "reasoning-schedule-boundaries-20261228",
        HERE.parent / "reasoning-quantified-polarity-dev-20261228",
        HERE.parent / "reasoning-signed-rendering-dev-20261228",
        HERE.parent / "reasoning-pack-feasibility-20261228",
        HERE.parent / "reasoning-query-only-ledgers-20261228",
        HERE.parent / "reasoning-alias-ledger-support-20261228",
        HERE.parent / "ordinary-language-exceptions-20261228",
        HERE.parent / "reasoning-alias-slot-control-20261228",
        HERE.parent / "reasoning-asof-ledger-versions-20261228",
        HERE.parent / "reasoning-rule-scope-language-20261228",
        HERE.parent / "reasoning-shared-cutoff-gaps-20261228",
        HERE.parent / "reasoning-uncertain-shared-cutoff-20261228",
        HERE.parent / "reasoning-scope-reinstatement-20261228",
    )
    for folder in (*previous_roots, *extra_prior_roots):
        previous = folder / "data"
        inventory = json.loads((previous / "MANIFEST.json").read_text())["files"]
        for name, entry in inventory.items():
            path = previous / name
            expected = entry if isinstance(entry, str) else entry["sha256"]
            if pilot.digest(path) != expected:
                raise ValueError(f"previous data do not match manifest: {name}")
            tagged = f"{folder.name}/{name}"
            named[tagged] = path
            if "train" not in name:
                guards[tagged] = path

    candidate = list(pilot.read(data / "train.jsonl.gz"))
    new_holdout = {
        "new-held": data / "held-input.jsonl.gz",
        "new-held-key": data / "held-key.jsonl.gz",
    }
    protected = pilot.HoldoutIndex({**guards, **new_holdout})
    for row in candidate:
        collision = protected.collision(row)
        if collision:
            raise ValueError(
                f"candidate row {row['id']} matches held material: {collision}"
            )
    new_index = pilot.HoldoutIndex(new_holdout)
    prior_rows = Counter()
    for name, path in named.items():
        for i, row in enumerate(pilot.read(path), start=1):
            prior_rows[name] += 1
            record = {
                **row,
                "prompt": row.get("prompt", row.get("text", "")),
                "response": row.get("response", ""),
            }
            if not isinstance(record.get("id"), str):
                record["id"] = f"audit-{name}-{i}"
            if new_index.collision(record):
                raise ValueError(f"new held collision in {name} at row {i}")

    qwen = pilot.Tokenizer.from_file(str(tokenizer_path))
    train_metrics = Counter()
    wanted = []
    for row, p, a in pilot.tokenize(qwen, candidate):
        if not pilot.TextBudget(p, a).complete(512):
            raise ValueError("truncated candidate row")
        wanted.append((row["id"], p, a))
        train_metrics[f"{row['language']}/supervised_tokens"] += a
        train_metrics[f"{row['language']}/max_total"] = max(
            train_metrics[f"{row['language']}/max_total"], p + a
        )
    with TemporaryDirectory() as work:
        scratch = Path(work)
        binary = native.compile_probe(lab, json_include, scratch)
        tokenizer_dir = scratch / "tokenizer"
        tokenizer_dir.mkdir()
        (tokenizer_dir / "tokenizer.json").symlink_to(tokenizer_path.resolve())
        output = scratch / "native.tsv"
        with output.open("wb") as native_out:
            subprocess.run(
                [binary, tokenizer_dir, data / "train.jsonl.gz", "layout"],
                stdout=native_out,
                check=True,
            )
        with output.open() as stream:
            for line, (ident, p, a) in zip(stream, wanted, strict=True):
                row_id, native_p, native_a, keep_p, keep_a, statements = (
                    line.strip().split("\t")
                )
                if (row_id, *map(int, (native_p, native_a, keep_p, keep_a))) != (
                    ident,
                    p,
                    a,
                    p,
                    a,
                ):
                    raise ValueError("native text-reader disagrees")
                if not statements.isdigit():
                    raise ValueError(f"native layout refused {ident}: {statements}")
        native_hash = pilot.digest(output)
    inputs = list(pilot.read(data / "held-input.jsonl.gz"))
    keys = {row["id"]: row for row in pilot.read(data / "held-key.jsonl.gz")}
    lengths = qwen.encode_batch(
        [row["prompt"] for row in inputs], add_special_tokens=False
    )
    held_metrics, pair_metrics = Counter(), {}
    for row, code in zip(inputs, lengths, strict=True):
        key = keys[row["id"]]
        lang = key["language"]
        size = len(code.ids)
        held_metrics[lang] = max(held_metrics[lang], size)
        cell = key["group_id"], lang, *(key[field] for field in pair_identity)
        pair_metrics.setdefault(cell, []).append(size)
    matching = Counter()
    for (_, lang, *_), lengths in pair_metrics.items():
        if len(lengths) != 2:
            raise ValueError("incomplete held matched pair")
        matching[lang] += len(set(lengths)) == 1
    for name, entry in manifest["files"].items():
        if pilot.digest(data / name) != entry["sha256"]:
            raise ValueError(f"qualification input changed: {name}")
    return {
        "frozen_base_sha256": base_hash,
        "tokenizer_sha256": config["tokenizer_sha256"],
        "native_revision": native.REVISION,
        "native_layout_tsv_sha256": native_hash,
        "native_complete_train_rows_at_512": len(wanted),
        "train": train_metrics,
        "held_raw_max": held_metrics,
        "held_polarity_pairs_match_raw_length": matching,
        "prior_rows_screened_for_new_held": prior_rows,
        "protected_rows_screened_against_new_train": protected.counts,
        "collision_count": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "base", "lab", "json-include"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = qualify(
        args.external, args.tokenizer, args.base, args.lab, args.json_include
    )
    print(json.dumps(report, sort_keys=True, indent=2))
