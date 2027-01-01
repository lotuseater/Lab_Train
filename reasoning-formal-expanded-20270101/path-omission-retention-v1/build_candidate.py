"""Audit fixed Stage A train banks and materialize a narrowly scoped add-on."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import AUDIT_HELD, BASE, CURVE, FROZEN, digest, records, task, unpack, write_gzip
from verify import logic

PIN = "0f027857ba29318b665790e04e54703e6dc26123"
EXPANDED = "reasoning-formal-expanded-20270101/data/train.jsonl.gz"
PATH = f"{CURVE}/w72-path-break-supplement/train.jsonl.gz"
CONJ = f"{CURVE}/w72-conjunct-gap-supplement/train.jsonl.gz"
TOLLENS = f"{CURVE}/w72-tollens/data/train.jsonl.gz"
PATH_CONTROL = f"{CURVE}/w72-tollens-combined-path/control/train.jsonl.gz"
VARIANTS = {
    "denial-complete": "false", "denial-missing": "unknown",
    "denial-path": "unknown", "denial-irrelevant": "false",
    "forward-complete": "true", "forward-missing": "unknown",
    "forward-path": "unknown", "forward-irrelevant": "true",
}


def grouped(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["world_id"]].append(row)
    return groups


def census(rows, keys):
    return {
        "variants": dict(Counter(row.get("variant", row["answer"]) for row in rows if task(row) in keys)),
        "worlds_by_depth": dict(Counter(rs[0]["depth"] for rs in grouped(
            [row for row in rows if task(row) in keys]).values())),
        "group_occupancy": dict(Counter(
            f"{sum(task(row) in keys for row in rs)}/{len(rs)}"
            for rs in grouped(rows).values())),
    }


def build(repo, out):
    pins = {}

    def read(path):
        blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{PIN}:{path}"])
        rows = unpack(blob)
        pins[path] = {"sha256": digest(blob), "rows": len(rows)}
        return blob, rows

    _, old = read(f"{BASE}/train.jsonl.gz")
    base_blob, base = read(EXPANDED)
    _, path = read(PATH)
    _, conj = read(CONJ)
    tollens_blob, tollens = read(TOLLENS)
    control_blob, _ = read(PATH_CONTROL)
    if control_blob != tollens_blob:
        raise ValueError("pathcontrol is not byte-identical to original tollens train")
    old_keys, base_keys = set(map(task, old)), set(map(task, base))
    audit = {}
    for name, rows, keys in [("refresh", old, old_keys), ("expanded", base, base_keys),
                             ("pathcontrol_static", tollens, set(map(task, tollens)))]:
        audit[name] = {"rows": len(rows), "subject": dict(Counter(r["subject"] for r in rows)),
                       "canonical_repeats": len(rows) - len(keys), "path366": census(path, keys),
                       "omission365": census(conj, keys),
                       "sign_twins": dict(Counter(r["answer"] for r in tollens if task(r) in keys))}

    # Independently screen every available named split except the sealed held97.
    # The old exact #368 TRAIN separation certificate covers held97.
    eval_paths = sorted(set(AUDIT_HELD) | {
        f"{BASE}/{name}.jsonl.gz" for name in FROZEN if name != "held_tollens_path"
    })
    eval_keys = set()
    for file in eval_paths:
        _, rows = read(file)
        eval_keys.update(map(task, rows))

    strata = defaultdict(list)
    for world, rows in grouped(conj).items():
        identities = {task(r) for r in rows}
        if identities & (base_keys | old_keys | eval_keys):
            continue
        if len(identities) != 8 or {r["variant"]: r["answer"] for r in rows} != VARIANTS:
            raise ValueError(f"incomplete contrast group {world}")
        strata[rows[0]["kind"], rows[0]["depth"]].append((world, rows))

    # Five fresh whole source worlds per cell is the least balanced increment
    # restoring the old unconditional omission fraction under uniform draws.
    if len(strata) != 12 or min(map(len, strata.values())) < 5:
        raise ValueError("insufficient stratum coverage")
    selected = [
        row for _, worlds in sorted(strata.items())
        for _, rows in sorted(worlds, key=lambda x: digest(("13557:" + x[0]).encode()))[:5]
        for row in rows
    ]
    seen = set()
    supplement = []
    for r in selected:
        if r["split"] != "train" or r["language"] != "en":
            raise ValueError("unexpected training source record")
        key = task(r)
        if key in seen:
            raise ValueError("duplicate add-on task")
        seen.add(key)
        statements, (_, query), inline_gold = records(r["formal"])
        if logic(statements, query) != r["answer"] or inline_gold != r["answer"]:
            raise ValueError(f"independent oracle disagreement in {r['id']}")
        formal_row = {k: r[k] for k in ("formal", "answer", "subject", "depth", "family", "witness_rules")}
        supplement.append(dict(formal_row, split="train", source="omission365", source_id=r["id"]))

    out.mkdir(parents=True, exist_ok=True)
    addon = out / "addon.train.jsonl.gz"
    write_gzip(addon, supplement)
    combined = base_blob + addon.read_bytes()
    if unpack(combined) != base + supplement:
        raise ValueError("combined train readback differs")
    manifest = {
        "source_commit": PIN, "inputs": pins, "audit": audit,
        "addon": {"rows": len(supplement), "worlds": len(grouped(selected)), "sha256": digest(addon.read_bytes()),
                  "labels": dict(Counter(r["answer"] for r in supplement)),
                  "worlds_per_kind_depth": 5, "restricted_to_train": True,
                  "canonical_overlap_refresh_expanded_and_screened_eval": 0},
        "combined": {"train_sha256": digest(combined), "rows": len(base) + len(supplement)},
        "held97_separation": "pinned #368 train/scoring separation certificate; payload never read",
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return combined


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--combined", type=Path)
    args = parser.parse_args()
    combined = build(args.repo, args.out)
    if args.combined:
        args.combined.write_bytes(combined)
