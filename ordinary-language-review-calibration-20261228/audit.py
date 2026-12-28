"""Screen rehearsal text against named pilot and evaluation sources."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

from build import HERE, digest
from score import read_bytes


def audit(external):
    root = HERE.parent
    ce = root/"mixed-topic-27b/candidates"
    spec = importlib.util.spec_from_file_location("ce_calibration_audit", ce/"ce-pilot-20261228/build.py")
    pilot = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = pilot
    spec.loader.exec_module(pilot)
    _, sources = pilot.data_sources(external)
    comparison = dict(sources)
    for folder in (ce/"coverage-20261228", ce/"operand-development-20261228",
                   root/"reasoning-conditional-joint-20261228", root/"reasoning-conditional-diagnostic-20261228"):
        path = folder/"data"
        manifest = json.loads((path/"MANIFEST.json").read_bytes())
        for name, record in manifest["files"].items():
            expected = record if isinstance(record, str) else record["sha256"]
            if pilot.digest(path/name) != expected:
                raise ValueError("comparison bank does not match its manifest")
            comparison[f"{folder.name}/{name}"] = path/name

    cards_path = HERE/"data/cards-a.jsonl"
    raw = cards_path.read_bytes()
    release = json.loads((cards_path.parent/"MANIFEST.json").read_bytes())
    if digest(raw) != release["files"][cards_path.name]["sha256"]:
        raise ValueError("calibration packet does not match manifest")
    cards = read_bytes(raw)
    rehearsal = pilot.HoldoutIndex({"calibration": cards_path})
    totals, collisions = Counter(), Counter()
    for name, path in comparison.items():
        for i, row in enumerate(pilot.read(path), 1):
            totals[name] += 1
            record = {**row, "prompt": row.get("prompt", row.get("text", "")),
                      "response": row.get("response", "")}
            if not isinstance(record.get("id"), str):
                record["id"] = f"audit-{name}-{i}"
            collision = rehearsal.collision(record)
            if collision:
                collisions[f"{name}/{collision}"] += 1
    if collisions:
        raise ValueError(f"calibration text overlaps protected material: {dict(collisions)}")
    if cards_path.read_bytes() != raw:
        raise ValueError("calibration packet changed during audit")
    return {"matched_source_rows": 0, "distinct_card_prompts": len({r["prompt"] for r in cards}),
            "named_source_rows": totals, "card_packet_sha256": digest(raw),
            "method": "#242 exact IDs/groups, normalized exact text and distinctive 5/13-word windows"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(audit(args.external), sort_keys=True, indent=2))
