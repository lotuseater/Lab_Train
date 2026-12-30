"""Audit the visible number surfaces and score full free responses."""
from collections import Counter, defaultdict
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re

from build import DECADES, SMALL

NUMBER = re.compile(r"0|[1-9][0-9]*")
ESSENTIAL = {
    ("en", "copy"): re.compile(r"Final count in the box: ([^.]+)\."),
    ("en", "compute"): re.compile(r"Opening count in the box: ([^.]+)\. Added to the box: ([^.]+)\. Taken from the box: ([^.]+)\."),
    ("uk", "copy"): re.compile(r"Підсумкова кількість у коробці: ([^.]+)\."),
    ("uk", "compute"): re.compile(r"Початкова кількість у коробці: ([^.]+)\. Додали в коробку: ([^.]+)\. Забрали з коробки: ([^.]+)\."),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(text, lang):
    folded = text.strip().casefold().replace("’", "'").replace("ʼ", "'")
    if NUMBER.fullmatch(folded):
        return (int(folded), "digits") if len(folded) <= 2 else (None, None)
    parts = re.split(r"(?:\s+|[-‐‑])", folded)
    if len(parts) == 1 and parts[0] in SMALL[lang]:
        return SMALL[lang].index(parts[0]), "words"
    if len(parts) not in (1, 2) or parts[0] not in DECADES[lang]:
        return None, None
    tens = DECADES[lang].index(parts[0]) + 2
    if len(parts) == 1:
        return 10 * tens, "words"
    if parts[1] in SMALL[lang][1:10]:
        return 10 * tens + SMALL[lang].index(parts[1]), "words"
    return None, None


def load(data):
    manifest = json.loads((data / "MANIFEST.json").read_bytes())
    tables = []
    for name in ("held-input.jsonl.gz", "held-key.jsonl.gz"):
        payload = (data / name).read_bytes()
        pin = manifest["files"][name]
        require(hashlib.sha256(payload).hexdigest() == pin["sha256"], f"digest mismatch: {name}")
        rows = list(map(json.loads, gzip.decompress(payload).splitlines()))
        require(len(rows) == pin["rows"] == 4096, f"row count mismatch: {name}")
        require(len({row["id"] for row in rows}) == len(rows), f"duplicate ID: {name}")
        tables.append(rows)
    return tables


def quantity_rows(prompts, keys):
    by_world_task = {}
    for prompt, key in zip(prompts, keys, strict=True):
        require(prompt.keys() == {"id", "prompt"} and prompt["id"] == key["id"], "bad prompt/key join")
        lines = prompt["prompt"].splitlines()
        match = ESSENTIAL[key["lang"], key["task"]].fullmatch(lines[1])
        require(match, f"unparseable visible quantities: {prompt['id']}")
        decoded = [decode(raw, key["lang"]) for raw in match.groups()]
        require(all(value is not None and form == key["source"] for value, form in decoded),
                "wrong input quantity surface")
        quantities = tuple(value for value, _ in decoded)
        value = quantities[0]
        if len(quantities) == 3:
            value = sum(quantities[:2]) - quantities[2]
            require(value not in quantities and min(quantities[0], value) >= 0, "bad computation guard")
        require(value == key["value"] and decode(key["answer"], key["lang"]) == (value, key["output"]),
                f"gold misclassified: {key['id']}")
        world_task = key["world"], key["task"]
        require(by_world_task.setdefault(world_task, quantities) == quantities, "paired operands changed")
        require(("Arabic digits" in lines[-1] or "арабськими цифрами" in lines[-1])
                == (key["output"] == "digits"), "instruction does not select output format")
        yield quantities


def verify(prompts, keys):
    require(len({row["prompt"] for row in prompts}) == 4096, "duplicate prompt")
    controls = defaultdict(list)
    cells = Counter()
    worlds = defaultdict(set)
    for key, quantities in zip(keys, quantity_rows(prompts, keys), strict=True):
        cell = tuple(key[f] for f in ("lang", "task", "source", "output"))
        require(cell not in worlds[key["world"]], "duplicate world cell")
        worlds[key["world"]].add(cell)
        cells[(*cell, key["value"])] += 1
        units = [v % 10 for v in quantities]
        value = units[0] if len(units) == 1 else sum(units[:2]) - units[2]
        controls["units_only"].append((value, key["output"]))
        controls["copy_opening"].append((quantities[0], key["output"]))
        controls["echo_source_surface"].append((key["value"], key["source"]))
    require(len(worlds) == 256 and all(len(v) == 16 for v in worlds.values()), "incomplete worlds")
    require(len(cells) == 1024 and set(cells.values()) == {4}, "imbalanced value/surface cells")
    return {name: score(keys, answers) for name, answers in controls.items()}


def score(keys, answers):
    groups = defaultdict(list)
    pairs = defaultdict(list)
    for key, (value, output) in zip(keys, answers, strict=True):
        numeric = value == key["value"]
        exact = numeric and output == key["output"]
        band = "0-9" if key["value"] < 10 else "10-19" if key["value"] < 20 else "20-63"
        cell = "/".join(key[f] for f in ("lang", "task", "source", "output"))
        for group in ("all", key["task"], cell, f"{cell}/{band}"):
            groups[group].append((key["world"], numeric, exact))
        pairs[key["world"], key["lang"]].append(exact)
    out = {}
    for group, records in groups.items():
        per_world = defaultdict(list)
        for world, _, exact in records:
            per_world[world].append(exact)
        out[group] = {
            "rows": len(records), "numeric_exact": sum(n for _, n, _ in records),
            "format_exact": sum(e for _, _, e in records),
            "strict_worlds": sum(all(flags) for flags in per_world.values()),
            "worlds": len(per_world),
        }
    out["joint_copy_compute_surfaces"] = {
        lang: {"all_8_exact": sum(all(flags) for (_, l), flags in pairs.items() if l == lang),
               "worlds": sum(l == lang for _, l in pairs)}
        for lang in ("en", "uk")
    }
    return out


def score_predictions(keys, path):
    by_id = {key["id"]: key for key in keys}
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        identity = record["id"]
        require(identity in by_id and identity not in found, f"unknown or duplicate result: {identity}")
        found[identity] = decode(record["answer"], by_id[identity]["lang"])
    report = score(keys, [found.get(key["id"], (None, None)) for key in keys])
    report["present_rows"] = len(found)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "data")
    cli.add_argument("--predictions", type=Path)
    args = cli.parse_args()
    prompts, keys = load(args.data)
    result = verify(prompts, keys)
    if args.predictions:
        result = score_predictions(keys, args.predictions)
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
