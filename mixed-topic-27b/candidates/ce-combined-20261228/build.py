"""Materialize the optional combined CE pack and audit whole-group exposure."""

import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PILOT = HERE.parent / "ce-pilot-20261228"
EXPOSURE = ROOT / "reasoning-conditional-diagnostic-20261228"
EXTENSIONS = {
    "probability-246": ROOT / "reasoning-conditional-joint-20261228",
    "schedule-249": ROOT / "reasoning-schedule-boundaries-20261228",
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def exposure(groups, ce_mass):
    lengths, buckets = Counter(), defaultdict(Counter)
    counts = Counter()
    unique = Counter()
    for rows in groups.values():
        if len({r["source"] for r in rows}) != 1:
            raise ValueError("mixed source group")
        unique[rows[0]["source"]] += 1
        weight = 1 / (len(groups) * len(rows))
        for row in rows:
            n = row["supervised_tokens"]
            lengths[n] += weight
            for bucket in (row["source"], f"language/{row['language']}"):
                buckets[bucket][n] += weight
                counts[bucket] += 1
    return {key: {"rows": counts[key], "groups": unique[key] if key in unique else None,
                  "draw_probability": round(sum(hist.values()), 8),
                  "expected_normalized_ce": round(ce_mass(lengths, hist, 8), 8)}
            for key, hist in sorted(buckets.items())}


def validate_native(native, lab, dep, tokenizer, path, selection):
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        probe = native.compile_probe(lab, dep, scratch)
        model = scratch / "tokenizer"
        model.mkdir()
        (model / "tokenizer.json").symlink_to(tokenizer.resolve())
        receipt = scratch / "layout.tsv"
        with receipt.open("wb") as stream:
            subprocess.run([probe, model, path, "layout"], stdout=stream, check=True)
        maximum = 0
        with receipt.open() as stream:
            for line, row in zip(stream, selection, strict=True):
                identifier, p, a, kept_p, kept_a, statements = line.rstrip("\n").split("\t")
                if (identifier != row["id"] or p != kept_p or a != kept_a or not statements.isdecimal()
                        or (int(p), int(a)) != (row["prompt_tokens"], row["supervised_tokens"])):
                    raise ValueError(f"native layout disagreement: {identifier}")
                maximum = max(maximum, int(statements))
        return {"rows": len(selection), "max_statements": maximum,
                "receipt_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
                "revision": native.REVISION}


def build(external, tokenizer_path, base, lab, dep, out):
    pilot = load(PILOT / "build.py", "combined_pilot")
    native = load(PILOT / "native_probe.py", "combined_native")
    sys.path.insert(0, str(EXPOSURE))
    try:
        mass = load(EXPOSURE / "audit.py", "combined_mass").update_mass
    finally:
        sys.path.pop(0)
    config, paths = pilot.data_sources(external)
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenizer")
    tokenizer = pilot.Tokenizer.from_file(str(tokenizer_path))
    admission_path = HERE.parent / "coverage-20261228/ADMISSION.json"
    pinned = json.loads(admission_path.read_text())["files"]["train.jsonl.gz"]
    if pilot.digest(base) != pinned:
        raise ValueError("wrong #244 materialized pack")
    base_selection = PILOT / "selection.jsonl.gz"
    base_selection_pin = json.loads((PILOT / "CENSUS.json").read_text())["files"][base_selection.name]
    if pilot.digest(base_selection) != base_selection_pin:
        raise ValueError("wrong #242 selection index")
    base_ids = {row["id"]: row["stratum"] for row in pilot.read(base_selection)}
    guards = {name: path for name, path in paths.items() if name not in pilot.PACK_TOPICS and name != "topics21"}
    folders = (HERE.parent/"coverage-20261228", HERE.parent/"operand-development-20261228",
               EXPOSURE, ROOT/"ordinary-language-review-calibration-20261228", *EXTENSIONS.values())
    source_checks = {base_selection: base_selection_pin, base: pinned}
    for folder in folders:
        data = folder / "data"
        manifest = json.loads((data/"MANIFEST.json").read_bytes())
        for filename, rec in manifest["files"].items():
            path = data / filename
            expected = rec if isinstance(rec, str) else rec["sha256"]
            if pilot.digest(path) != expected:
                raise ValueError(f"bank digest mismatch: {path}")
            source_checks[path] = expected
            if filename.startswith(("held-", "graph-held-", "prose-held-", "dev-", "cards-")):
                guards[f"{folder.name}/{filename}"] = path
    protected = pilot.HoldoutIndex(guards)
    blocked, groups, content = {}, defaultdict(list), []
    seen = set()
    banks = [(None, base), *((name, folder/"data/train.jsonl.gz") for name, folder in EXTENSIONS.items())]
    for source, path in banks:
        for row, p, a in pilot.tokenize(tokenizer, list(pilot.read(path))):
            ident, group = row["id"], row["group_id"]
            if ident in seen:
                raise ValueError(f"duplicate ID: {ident}")
            seen.add(ident)
            kind = source or (f"pilot/{base_ids[ident]}" if ident in base_ids else row["topic"] + "-244")
            matched = protected.collision(row)
            if matched:
                blocked.setdefault(group, set()).add(matched)
            if not pilot.TextBudget(p, a).complete(512):
                blocked.setdefault(group, set()).add("incomplete-at-512")
            index = {"id": ident, "group_id": group, "language": row["language"], "source": kind,
                     "prompt_tokens": p, "supervised_tokens": a}
            groups[group].append(index)
            content.append((group, row, index))
    keep = {key: rows for key, rows in groups.items() if key not in blocked}
    selection = [idx for group, _, idx in content if group in keep]
    train = [row for group, row, _ in content if group in keep]
    if not train or not all(any(row["source"] == x for row in selection) for x in EXTENSIONS):
        raise ValueError("an extension was entirely rejected")
    out.mkdir(parents=True, exist_ok=True)
    data_path, index_path = out/"train.jsonl.gz", out/"selection.jsonl.gz"
    pilot.write_gzip(data_path, train)
    pilot.write_gzip(index_path, selection)
    stages = {
        "protected-base": tuple(EXTENSIONS),
        "plus-246": ("schedule-249",),
        "plus-246-and-249": (),
    }
    report = {
        "base_244_sha256": pinned, "context_cap": 512, "tokenizer_sha256": config["tokenizer_sha256"],
        "rows": len(selection), "groups": len(keep),
        "blocked_rows": len(content)-len(selection), "blocked_groups": {g:sorted(v) for g,v in blocked.items()},
        "supervised_tokens_per_pass": sum(r["supervised_tokens"] for r in selection),
        "protected_rows": protected.counts,
        "files": {p.name: pilot.digest(p) for p in (data_path, index_path)},
        "native": validate_native(native, lab, dep, tokenizer_path, data_path, selection),
        "iid_replay_draws_per_update": 8,
        "exposure": {
            label: exposure({g:r for g,r in keep.items() if r[0]["source"] not in excluded}, mass)
            for label, excluded in stages.items()
        },
    }
    if any(pilot.digest(path) != expected for path, expected in source_checks.items()):
        raise ValueError("source changed during qualification")
    (out/"MANIFEST.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "base", "lab", "json-include", "out"):
        p.add_argument("--"+name, type=Path, required=True)
    args = p.parse_args()
    build(args.external, args.tokenizer, args.base, args.lab, args.json_include, args.out)
