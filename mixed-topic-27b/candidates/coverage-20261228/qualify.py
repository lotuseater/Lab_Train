"""Build an opt-in whole-group overlay on the frozen #242 CE selection."""

import argparse
from collections import Counter, defaultdict
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from build import HERE, write


def pilot_module(name="build"):
    path = HERE.parent / "ce-pilot-20261228" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"ce_pilot_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def qualify(external, tokenizer_file, base, out, lab=None, json_include=None):
    pilot = pilot_module()
    config, inputs = pilot.data_sources(external)
    if pilot.digest(tokenizer_file) != config["tokenizer_sha256"]:
        raise ValueError("tokenizer differs from #242")
    expected = json.loads((pilot.HERE / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]
    if pilot.digest(base) != expected:
        raise ValueError("baseline pack differs from #242")
    data = HERE / "data"
    manifest_path = data / "MANIFEST.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    def check_bank():
        if (manifest_path.read_bytes() != manifest_bytes or any(
                pilot.digest(data / name) != info["sha256"] for name, info in manifest["files"].items())):
            raise ValueError("coverage bank does not match its frozen manifest")
    check_bank()
    old_guards = {name: path for name, path in inputs.items()
                  if name not in pilot.PACK_TOPICS and name != "topics21"}
    frozen_index = pilot.HoldoutIndex(old_guards)
    new_guards = {f"{topic}-{kind}": data / f"{topic}-held-{kind}.jsonl.gz"
                  for topic in ("graph", "prose") for kind in ("input", "key")}
    new_index = pilot.HoldoutIndex(new_guards)
    older = list(pilot.read(base))
    if len({r["id"] for r in older}) != len(older):
        raise ValueError("duplicate ID in pinned baseline")
    blocked_base = {}
    for row in older:
        collision = new_index.collision(row)
        if collision:
            blocked_base[row["group_id"]] = collision
    # The original text pack and old held banks keep their exact release bytes.
    kept_base = [row for row in older if row["group_id"] not in blocked_base]

    tokenizer = pilot.Tokenizer.from_file(str(tokenizer_file))
    grouped = defaultdict(list)
    reasons = defaultdict(set)
    caps = (160, 384, 512)
    census = defaultdict(Counter)
    for topic in ("graph", "prose"):
        rows = list(pilot.read(data / f"{topic}-train.jsonl.gz"))
        for row, p, a in pilot.tokenize(tokenizer, rows):
            group = row["group_id"]
            reason = frozen_index.collision(row) or new_index.collision(row)
            if reason:
                reasons[group].add(reason)
            budget = pilot.TextBudget(p, a)
            if not budget.complete(512):
                reasons[group].add("over-cap-or-incomplete")
            grouped[group].append((topic, row, budget))
            counts = census[f"{topic}/{row['language']}"]
            counts["rows"] += 1
            counts["max_prompt_plus_answer"] = max(counts["max_prompt_plus_answer"], p+a)
            for cap in caps:
                counts[f"{cap}/complete"] += budget.complete(cap)

    accepted = [item for group, rows in grouped.items() if not reasons[group] for item in rows]
    if not accepted:
        raise ValueError("empty coverage overlay")
    out.mkdir(parents=True, exist_ok=True)
    add_path = out / "addon-train.jsonl.gz"
    combined = out / "train.jsonl.gz"
    index = out / "addon-selection.jsonl.gz"
    addon = [r for _, r, _ in accepted]
    if len({r["id"] for r in (*kept_base, *addon)}) != len(kept_base) + len(addon):
        raise ValueError("duplicate combined ID")
    write(add_path, addon)
    write(combined, (*kept_base, *addon))
    write(index, ({"id": r["id"], "language": r["language"], "group_id": r["group_id"],
                  "family": r["source_family"], "prompt_tokens": b.prompt, "supervised_tokens": b.answer}
                 for _, r, b in accepted))
    audited = defaultdict(Counter)
    for topic, r, budget in accepted:
        audited[f"{topic}/{r['language']}"].update({"rows": 1, "supervised_tokens": budget.answer})
    audit = {
        "base_sha256": expected, "base_rows": len(older), "base_groups": len({r["group_id"] for r in older}),
        "excluded_baseline_groups": blocked_base, "excluded_baseline_rows": len(older) - len(kept_base),
        "excluded_addon_groups": {group: sorted(labels) for group, labels in reasons.items() if labels},
        "added_rows": len(addon), "added_groups": dict(Counter(
            rows[0][0] for grp, rows in grouped.items() if not reasons[grp])),
        "combined_rows": len(kept_base) + len(addon),
        "combined_groups": len({r["group_id"] for r in (*kept_base, *addon)}),
        "candidate_before_group_filter": census, "candidate_after_group_filter": audited,
        "protected_old_inputs": frozen_index.counts, "protected_new_inputs": new_index.counts,
        "files": {path.name: pilot.digest(path) for path in (add_path, combined, index)},
        "tokenizer_sha256": config["tokenizer_sha256"],
    }
    if lab and json_include:
        helper = pilot_module("native_probe")
        layout_path = out / "addon-native.tsv"
        with tempfile.TemporaryDirectory() as scratch_name:
            scratch = Path(scratch_name)
            binary = helper.compile_probe(lab, json_include, scratch)
            token_dir = scratch / "tokenizer"
            token_dir.mkdir()
            (token_dir / "tokenizer.json").symlink_to(tokenizer_file.resolve())
            with layout_path.open("wb") as stream:
                subprocess.run([binary, token_dir, add_path, "layout"], check=True, stdout=stream)
        maximum = 0
        with layout_path.open() as stream:
            for line, (_, row, budget) in zip(stream, accepted, strict=True):
                ident, p, a, keep_p, keep_a, statements = line.rstrip("\n").split("\t")
                if (row["id"] != ident or (int(p), int(a)) != (budget.prompt, budget.answer)
                        or p != keep_p or a != keep_a or not statements.isdecimal()):
                    raise ValueError(f"native layout disagrees on {ident}: {statements}")
                maximum = max(maximum, int(statements))
        audit["native_addon"] = {"rows": len(addon), "max_statements": maximum,
                                 "tsv_sha256": pilot.digest(layout_path)}
    check_bank()
    (out / "ADMISSION.json").write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("external", "tokenizer", "base", "out"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--lab", type=Path)
    parser.add_argument("--json-include", type=Path)
    args = parser.parse_args()
    if bool(args.lab) != bool(args.json_include):
        parser.error("--lab and --json-include must be given together")
    qualify(args.external, args.tokenizer, args.base, args.out, args.lab, args.json_include)
