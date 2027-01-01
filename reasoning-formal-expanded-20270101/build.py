"""Build the train-only Stage A extension and carry forward exact evaluation pins."""
from collections import Counter
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

HOME = Path(__file__).resolve().parent
REV = "a73ab2751df0a4aca265a1118fb66f135c8d7471"
BASE = "reasoning-formal-refresh-20261230/data"
CURVE = "reasoning-formal-curve-20261225"
DIRECTION = "reasoning-glue-direction-20270101"
SOURCES = {
    "refresh": (f"{BASE}/train.jsonl.gz",),
    "proof425": tuple(f"reasoning-g3-proof-locality-20270101/data/train-{i:02d}.jsonl.gz" for i in range(4)),
    "direction430": (f"{DIRECTION}/b2/varied/train.jsonl.gz",),
    "path366": (f"{CURVE}/w72-path-break-supplement/train.jsonl.gz",),
    "count370": (f"{CURVE}/w72-long-count-supplement/data/train.jsonl.gz",),
    "evidence405": (f"{CURVE}/w72-evmix/data/train.jsonl.gz",),
    "background418": ("reasoning-g3-background-20261231/data/train.jsonl.gz",),
    "scope419": ("reasoning-g3-implication-scope-20261231/data/train.jsonl.gz",),
}
FROZEN = ("dev", "digits", "held_all", "held_longcount", "held_tollens", "held_tollens_path", "long", "other", "words")
EVIDENCE_HELD = f"{CURVE}/w72-evmix/data/held_evidence.jsonl.gz"
AUDIT_HELD = (
    EVIDENCE_HELD,
    f"{CURVE}/w72-evmix/data/dev.jsonl.gz",
    f"{CURVE}/w72-path-break-supplement/dev.jsonl.gz",
    f"{CURVE}/w72-long-count-supplement/data/dev.jsonl.gz",
    *(f"{DIRECTION}/{split}.jsonl.gz" for split in ("dev", "long", "confirm")),
    *(f"reasoning-g3-{panel}-20261230/data/held_{lang}.jsonl.gz"
      for panel in ("unseen-wording", "query-swap") for lang in ("en", "uk")),
)
SLOT = re.compile(r"\s*([a-z0-9_]+)\(([^()]*)\)\s*")


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def fetch(repo, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{REV}:{path}"])


def unpack(blob):
    return [json.loads(line) for line in gzip.decompress(blob).splitlines()]


def records(formal):
    problem, sep, answer = formal.rpartition("=>")
    if not sep:
        problem, answer = formal, None
    parts = []
    for clause in problem.split(";"):
        match = SLOT.fullmatch(clause)
        if not match:
            raise ValueError(f"invalid formal clause: {clause}")
        op, raw = match.groups()
        parts.append((op, tuple(" ".join(value.split()) for value in raw.split(","))))
    if not parts or not parts[-1][0].startswith("q_") or any(op.startswith("q_") for op, _ in parts[:-1]):
        raise ValueError("expected one final query")
    return parts[:-1], parts[-1], answer.strip().removesuffix(".") if answer is not None else None


def task(row):
    statements, query, answer = records(row["formal"])
    if answer is not None and answer != row["answer"]:
        raise ValueError("formal and separate answer disagree")
    subject = {"q_logic": "logic", "q_chance": "ahead", "q_count": "counts"}[query[0]]
    if row.get("subject", subject) != subject:
        raise ValueError("subject and query disagree")
    # Counts describe a sequence. Logic/chance state equivalent rule sets in any order.
    if subject != "counts":
        statements = sorted(
            (op, tuple(sorted(args)) if op == "r_ifnot"
             else (*sorted(args[:2]), args[2]) if op == "r_and" else args)
            for op, args in statements)
    return tuple(statements), query


def write_gzip(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as out:
        for row in rows:
            out.write((json.dumps(row, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode())


def build(repo, out):
    out.mkdir(parents=True, exist_ok=True)
    eval_paths = {f"{split}.jsonl.gz": f"{BASE}/{split}.jsonl.gz" for split in FROZEN}
    eval_paths["held_evidence.jsonl.gz"] = EVIDENCE_HELD
    manifest = {"source_commit": REV, "inputs": {}, "evaluation": {}, "overlap_targets": {},
                "canonicalization": "names and order of count events preserved; sort logic/chance clauses, symmetric signed exclusion and conjunct order",
                "train_outputs_only": True}
    forbidden = {}
    for path in sorted(set(eval_paths.values()) | set(AUDIT_HELD)):
        blob = fetch(repo, path)
        keys = [task(row) for row in unpack(blob)]
        manifest["overlap_targets"][path] = {"sha256": digest(blob), "rows": len(keys)}
        for key in keys:
            forbidden.setdefault(key, path)
    for dest, path in eval_paths.items():
        blob = fetch(repo, path)
        (out / dest).write_bytes(blob)
        manifest["evaluation"][dest] = {"path": path, "sha256": digest(blob)}

    accepted, observed, subjects = [], {}, Counter()
    for source, paths in SOURCES.items():
        stats = Counter()
        file_pins = []
        for path in paths:
            blob = fetch(repo, path)
            rows = unpack(blob)
            file_pins.append({"path": path, "sha256": digest(blob), "rows": len(rows)})
            for row in rows:
                split = row.get("split")
                group = row.get("group_id", "")
                pinned_legacy = split is None and (
                    (source in ("refresh", "evidence405") and "/train/" in group)
                    or (source == "refresh" and row.get("id", "").startswith("gb-native-"))
                    or (source == "evidence405" and group.startswith("taught/")))
                if split != "train" and not pinned_legacy:
                    raise ValueError(f"{path}: non-training source row {split!r}")
                key = task(row)
                stats["rows"] += 1
                if key in forbidden:
                    stats["excluded_evaluation_overlap"] += 1
                    if source == "refresh":
                        raise ValueError(f"refresh overlaps {forbidden[key]}")
                    continue
                if key in observed:
                    previous_answer, previous_source = observed[key]
                    if previous_answer != row["answer"]:
                        raise ValueError(f"conflicting gold across {source} and {previous_source}")
                    stats["duplicate_canonical_task"] += 1
                    stats["already_in_refresh" if previous_source == "refresh" else "duplicate_outside_refresh"] += 1
                    continue
                observed[key] = row["answer"], source
                result = {k: row[k] for k in ("formal", "answer", "subject", "rounds", "depth", "family",
                                               "pair", "witness_rules") if k in row}
                result.update(split="train", source=source, source_row=stats["rows"] - 1)
                accepted.append(result)
                stats["accepted"] += 1
                subjects[row["subject"]] += 1
        manifest["inputs"][source] = {"files": file_pins, **stats}
    train = out / "train.jsonl.gz"
    write_gzip(train, accepted)
    manifest["train"] = {"rows": len(accepted), "sha256": digest(train.read_bytes()), "subjects": subjects}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HOME.parent)
    parser.add_argument("--out", type=Path, default=HOME / "data")
    args = parser.parse_args()
    build(args.source, args.out)
