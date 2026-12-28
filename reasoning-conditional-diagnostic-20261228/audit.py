"""Check development isolation, context, and optional #246 CE mass."""

import argparse
from collections import Counter, defaultdict
import importlib.util
import json
from pathlib import Path
import sys

from score import read


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CANDIDATES = ROOT / "mixed-topic-27b/candidates"


def load_pilot():
    path = CANDIDATES / "ce-pilot-20261228/build.py"
    spec = importlib.util.spec_from_file_location("ce_for_conditional_diagnostic", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def convolution(left, right):
    return [sum(left[k] * right[i-k] for k in range(max(0, i-len(right)+1), min(i+1, len(left))))
            for i in range(len(left)+len(right)-1)]


def update_mass(all_lengths, focus, batch_size):
    max_len = max(all_lengths)
    distribution = [all_lengths[i] for i in range(max_len+1)]
    other = [1.0]
    for _ in range(batch_size - 1):
        other = convolution(other, distribution)
    return batch_size * sum(mass * weight * sum(p / (weight + total) for total, p in enumerate(other))
                            for weight, mass in focus.items())


def exposure(pilot, tokenizer):
    groups = defaultdict(list)
    ce = CANDIDATES / "ce-pilot-20261228"
    coverage = CANDIDATES / "coverage-20261228"
    base_selection = ce / "selection.jsonl.gz"
    addon_selection = coverage / "addon-selection.jsonl.gz"
    for path, manifest, field in ((base_selection, ce/"CENSUS.json", "selection.jsonl.gz"),
                                  (addon_selection, coverage/"ADMISSION.json", "addon-selection.jsonl.gz")):
        if pilot.digest(path) != json.loads(manifest.read_text())["files"][field]:
            raise ValueError("previous selection has changed")
        for row in pilot.read(path):
            groups[row["group_id"]].append((row["supervised_tokens"], False))
    extra = ROOT / "reasoning-conditional-joint-20261228/data/train.jsonl.gz"
    expected = json.loads(extra.with_name("MANIFEST.json").read_text())["files"][extra.name]["sha256"]
    if pilot.digest(extra) != expected:
        raise ValueError("#246 training data have changed")
    for row, p, a in pilot.tokenize(tokenizer, list(pilot.read(extra))):
        if not pilot.TextBudget(p, a).complete(512):
            raise ValueError("unexpected #246 clipping")
        groups[row["group_id"]].append((a, True))
    if any(len({is_focus for _, is_focus in members}) != 1 for members in groups.values()):
        raise ValueError("mixed group provenance")
    length, focus = Counter(), Counter()
    for members in groups.values():
        probability = 1 / (len(groups) * len(members))
        for tokens, is_focus in members:
            length[tokens] += probability
            if is_focus:
                focus[tokens] += probability
    return {
        "method": "Analytic IID uniform group then uniform member, 8 draws, normalize CE by each update's label sum",
        "groups": len(groups), "rows": sum(map(len, groups.values())),
        "focus_rows": sum(is_focus for members in groups.values() for _, is_focus in members),
        "focus_row_draw_probability": round(sum(focus.values()), 8),
        "focus_expected_ce_coefficient": round(update_mass(length, focus, 8), 8),
        "focus_ratio_of_expected_label_tokens": round(
            sum(n * p for n, p in focus.items()) / sum(n * p for n, p in length.items()), 8),
    }


def audit(external, tokenizer_path, base):
    pilot = load_pilot()
    config, sources = pilot.data_sources(external)
    if pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("wrong tokenizer")
    if pilot.digest(base) != json.loads((pilot.HERE / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]:
        raise ValueError("wrong #242 materialized release")
    comparison = {"ce242": base, **sources}
    for folder in (CANDIDATES/"coverage-20261228", CANDIDATES/"operand-development-20261228",
                   ROOT/"reasoning-conditional-joint-20261228"):
        path = folder / "data"
        manifest = json.loads((path/"MANIFEST.json").read_text())
        for name, entry in manifest["files"].items():
            expected = entry if isinstance(entry, str) else entry["sha256"]
            if pilot.digest(path / name) != expected:
                raise ValueError("comparison file hash mismatch")
            comparison[f"{folder.name}/{name}"] = path / name
    data = HERE / "data"
    manifest = json.loads((data/"MANIFEST.json").read_text())
    candidate = data/"dev-input.jsonl.gz"
    dev = pilot.HoldoutIndex({"new-development": candidate})
    checked = Counter()
    for name, path in comparison.items():
        for i, row in enumerate(pilot.read(path), start=1):
            checked[name] += 1
            record = {**row, "prompt": row.get("prompt", row.get("text", "")), "response": row.get("response", "")}
            if not isinstance(record.get("id"), str):
                record["id"] = f"{name}/{i}"
            if dev.collision(record):
                raise ValueError(f"development collision at {name}/{i}")
    key = {r["id"]: r for r in read(data/"dev-key.jsonl.gz")}
    prompts = read(candidate)
    tokenizer = pilot.Tokenizer.from_file(str(tokenizer_path))
    lengths = tokenizer.encode_batch([r["prompt"] for r in prompts], add_special_tokens=False)
    maxima, pairs = Counter(), {}
    for row, tokens in zip(prompts, lengths, strict=True):
        meta = key[row["id"]]
        lang = meta["language"]
        length = len(tokens.ids)
        maxima[lang] = max(maxima[lang], length)
        pairs[meta["group_id"], lang, meta["swapped"]] = length
    for name, expected in manifest["files"].items():
        if pilot.digest(data/name) != expected:
            raise ValueError("development data changed during audit")
    return {"named_rows_checked": checked, "detected_collisions": 0,
            "raw_prompt_max": maxima, "length_matched_pairs": sum(
                n == pairs[g, l, 1] for (g, l, arm), n in pairs.items() if arm == 0),
            "tokenizer_sha256": config["tokenizer_sha256"], "optional_246_ce_mass": exposure(pilot, tokenizer)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "tokenizer", "base"):
        p.add_argument("--" + name, required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.external, args.tokenizer, args.base), sort_keys=True, indent=2))
