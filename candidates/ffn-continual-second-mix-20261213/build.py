#!/usr/bin/env python3
"""Reproducible synthetic fact acquisition panel for a Qwen adapter follow-up.

Public TRAIN/DEVELOPMENT candidate only; no model weights or hidden test data.
No external dependencies. Output is newly created and never overwritten.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

N_ENTITIES = 600
BATCH_SIZE = 200
N_VALUES = 10
ATTRS = (
    ("energy_key", "energy key", "EK"),
    ("routing_key", "routing key", "RK"),
    ("material_key", "material key", "MK"),
    ("sensor_key", "sensor key", "SK"),
    ("service_key", "service key", "VK"),
    ("permit_key", "permit key", "PK"),
)
TRAIN = (
    "Registry record for {entity}: {attribute} =",
    "The {attribute} assigned to {entity} is",
    "For facility {entity}, enter its {attribute}:",
    "Complete the {attribute} entry for {entity} with",
    "The official {attribute} of {entity} reads",
    "Facility {entity} has this {attribute}:",
    "Under {attribute}, the record for {entity} says",
    "Confirmed {attribute} value at {entity}:",
)
HELD = (
    "Which {attribute} belongs to {entity}? Only the code:",
    "Retrieve {entity}'s {attribute}. Answer with the code:",
    "What code is recorded for {entity} under {attribute}?",
)
MASK64 = (1 << 64) - 1
FNV_OFFSET = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3


def hash64(*parts) -> int:
    value = FNV_OFFSET
    for byte in "|".join(str(p) for p in parts).encode("utf-8"):
        value = ((value ^ byte) * FNV_PRIME) & MASK64
    # Final avalanche removes FNV's poor correlations across salted prefixes.
    # This is deterministic, noncryptographic assignment for a public dataset.
    value = ((value ^ (value >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    value = ((value ^ (value >> 27)) * 0x94D049BB133111EB) & MASK64
    return value ^ (value >> 31)


def entity_name(seed: int, index: int) -> str:
    return f"Unit-{hash64('entity', seed, index):016x}"


def candidate_values(attr):
    return [f"{attr[2]}{i:02d}" for i in range(N_VALUES)]


def facts(seed: int):
    """Stable balanced assignments, exactly 20 per value and batch/attribute."""
    if type(seed) is not int or not 0 <= seed <= 65535:
        raise ValueError("seed must be an integer in 0..65535")
    assignments = {}
    for batch in range(3):
        indices = range(batch * BATCH_SIZE, (batch + 1) * BATCH_SIZE)
        for slug, _, prefix in ATTRS:
            ranked = sorted(indices, key=lambda i: (hash64("assign", seed, batch, slug, i), i))
            for rank, index in enumerate(ranked):
                assignments[index, slug] = f"{prefix}{rank % N_VALUES:02d}"
    rows = []
    for i in range(N_ENTITIES):
        for slug, title, prefix in ATTRS:
            rows.append({
                "fact_id": f"fm2-s{seed:04d}-e{i:03d}-{slug}",
                "seed": seed,
                "batch": i // BATCH_SIZE,
                "entity": entity_name(seed, i),
                "attribute": slug,
                "attribute_name": title,
                "answer": assignments[i, slug],
            })
    assert len(rows) == N_ENTITIES * len(ATTRS)
    assert len({r["fact_id"] for r in rows}) == len(rows)
    assert len({r["entity"] for r in rows}) == N_ENTITIES
    return rows


def anchor_tsv(seed=0):
    """Compact canonical fact bank; independent of paraphrase rendering."""
    lookup = {(r["entity"], r["attribute"]): r["answer"] for r in facts(seed)}
    headers = ["entity", "batch"] + [a[0] for a in ATTRS]
    lines = ["\t".join(headers)]
    for i in range(N_ENTITIES):
        name = entity_name(seed, i)
        lines.append("\t".join([name, str(i // BATCH_SIZE)] +
                               [lookup[name, a[0]] for a in ATTRS]))
    return ("\n".join(lines) + "\n").encode("utf-8")


def records(seed: int):
    for row in facts(seed):
        for split, templates in (("train", TRAIN), ("template_heldout", HELD)):
            for ti, template in enumerate(templates):
                prompt = template.format(entity=row["entity"], attribute=row["attribute_name"])
                target = " " + row["answer"]
                item = {
                    "id": row["fact_id"] + f"-{split}-t{ti}",
                    "fact_id": row["fact_id"],
                    "seed": seed,
                    "batch": row["batch"],
                    "entity": row["entity"],
                    "attribute": row["attribute"],
                    "split": split,
                    "template_id": ti,
                    "prompt": prompt,
                    "target": target,
                }
                if split == "train":
                    item["full_text"] = prompt + target + "."
                else:
                    item["candidate_values"] = candidate_values(next(a for a in ATTRS if a[0] == row["attribute"]))
                yield item


def _write(path: Path, rows):
    sha = hashlib.sha256()
    count = 0
    with path.open("xb") as stream:
        for item in rows:
            line = (json.dumps(item, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")) + "\n").encode("utf-8")
            stream.write(line)
            sha.update(line)
            count += 1
    return dict(path=path.name, rows=count, bytes=path.stat().st_size, sha256=sha.hexdigest())


def build(seed: int, out: Path):
    # This refuses overwriting a prior result and protects the original version.
    if out.exists():
        raise FileExistsError(f"destination already exists: {out}")
    if seed == 0:
        anchor = Path(__file__).with_name("facts-s0.tsv")
        if anchor.is_file() and anchor.read_bytes() != anchor_tsv(0):
            raise ValueError("source anchor disagrees with deterministic generator")
    out.mkdir(parents=True, exist_ok=False)
    try:
        facts_output = _write(out / "facts.jsonl", facts(seed))
        train_output = _write(out / "train.jsonl",
                              (item for item in records(seed) if item["split"] == "train"))
        heldout_output = _write(out / "template-heldout.jsonl",
                               (item for item in records(seed) if item["split"] == "template_heldout"))
        summary = {
            "schema": "lab.train.ffn-continual-second-mix.v1",
            "status": "public_candidate_not_admitted",
            "seed": seed,
            "entities": N_ENTITIES,
            "facts": N_ENTITIES * len(ATTRS),
            "batches": 3,
            "entities_per_batch": BATCH_SIZE,
            "attributes": [a[0] for a in ATTRS],
            "value_codes_per_attribute": N_VALUES,
            "train_templates_per_fact": len(TRAIN),
            "template_heldout_per_fact": len(HELD),
            "training_rows_per_batch": BATCH_SIZE * len(ATTRS) * len(TRAIN),
            "split": "paraphrase-disjoint, NOT entity-disjoint or blinded",
            "source": "synthetic original facility codes, deterministic FNV1a64+SplitMix avalanche rank-balanced mappings",
            "limitations": ["no model training", "no tokenizer costs", "not an independent sealed evaluation",
                            "native original Qwen runner format not yet qualified"],
            "files": [facts_output, train_output, heldout_output],
        }
        (out / "manifest.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return summary
    except Exception:
        # Preserve an incomplete output for diagnosis; do not silently reuse it.
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    try:
        summary = build(args.seed, args.out)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
