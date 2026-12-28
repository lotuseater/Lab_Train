"""Build pinned formal records and score paired intervention receipts for #255."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from score import index, read, score

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
CONTRACT = "query-ledger-trace.v1"
ARMS = ("natural", "gold_record", "gold_verdict")
PINNED = {
    "dev-input.jsonl.gz": "0a8eb1996bc4cee51ddc49405d10d07ac3b4d277d7f32bb02d0535ecf491dd3f",
    "dev-key.jsonl.gz": "f4d8e31d0d703b105c92e0e8a866b7299421cff87fdbbbd77eb9f152b275cc80",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parsed_record(prompt):
    _, bounds, *entries, _, claim = prompt.splitlines()
    blank = list(map(int, re.findall(r"\d+", bounds)))
    counts = {
        name: [int(a), int(b)]
        for name, a, b in (
            re.fullmatch(r"([ABC]): [^\d]+(\d+), [^\d]+(\d+), [^\d]+\.", line).groups()
            for line in entries
        )
    }
    target, threshold = re.search(r"\b([ABC])\b[^\d]+(\d+)\.$", claim).groups()
    return {
        "entries": counts,
        "blank": blank,
        "target": target,
        "threshold": int(threshold),
    }


def valid_record(record):
    return (
        isinstance(record, dict)
        and set(record) == {"entries", "blank", "target", "threshold"}
        and isinstance(record["target"], str)
        and record["target"] in ("A", "B", "C")
        and type(record["threshold"]) is int
        and 0 <= record["threshold"] <= 10000
        and isinstance(record["entries"], dict)
        and set(record["entries"]) == {"A", "B", "C"}
        and all(valid_pair(values) for values in record["entries"].values())
        and valid_pair(record["blank"])
        and record["blank"][0] <= record["blank"][1]
    )


def valid_pair(values):
    return (
        isinstance(values, list)
        and len(values) == 2
        and all(type(value) is int and 0 <= value <= 10000 for value in values)
    )


def decide(record):
    if not valid_record(record):
        raise ValueError("invalid formal record")
    known = sum(record["entries"][record["target"]])
    lower, upper = record["blank"]
    threshold = record["threshold"]
    if known + lower >= threshold:
        return "true"
    if known + upper < threshold:
        return "false"
    return "unknown"


def gold_rows():
    for name, sha in PINNED.items():
        if digest((DATA / name).read_bytes()) != sha:
            raise ValueError(f"wrong frozen fixture: {name}")
    keys = index(read(DATA / "dev-key.jsonl.gz"))
    inputs = index(read(DATA / "dev-input.jsonl.gz"))
    if keys.keys() != inputs.keys():
        raise ValueError("fixture ID mismatch")

    records = []
    shared = defaultdict(list)
    for ident, row in inputs.items():
        prompt = row["prompt"]
        record = parsed_record(prompt)
        key = keys[ident]
        if record["target"] != key["target"] or decide(record) != key["verdict"]:
            raise ValueError(f"record disagrees with frozen key: {ident}")
        records.append(
            {"id": ident, "prompt_sha256": digest(prompt.encode()), "record": record}
        )
        shared[key["group_id"]].append(
            {k: v for k, v in record.items() if k != "target"}
        )
    if any(
        len(group) != 12 or any(record != group[0] for record in group)
        for group in shared.values()
    ):
        raise ValueError(
            "world evidence disagrees across translations, queries or layouts"
        )
    return records


def export(path):
    rows = gold_rows()
    payload = "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows)
    path.write_bytes(gzip.compress(payload.encode(), mtime=0))


def normalized(answer):
    line = next((line.strip() for line in answer.splitlines() if line.strip()), "")
    return unicodedata.normalize("NFC", line).casefold().strip(' «»".!')


def evaluate(receipt, formal_path):
    binding = {
        "contract": CONTRACT,
        "input_sha256": PINNED["dev-input.jsonl.gz"],
        "key_sha256": PINNED["dev-key.jsonl.gz"],
        "formal_sha256": digest(formal_path.read_bytes()),
    }
    if receipt["binding"] != binding:
        raise ValueError("receipt binding mismatch")
    keys = index(read(DATA / "dev-key.jsonl.gz"))
    formal = index(read(formal_path))
    if list(formal.values()) != gold_rows():
        raise ValueError("formal fixture disagrees with the frozen inputs")
    observations = index(receipt["rows"])
    if observations.keys() != keys.keys():
        raise ValueError("missing or unexpected receipt IDs")

    stages = defaultdict(Counter)
    outputs = {arm: [] for arm in ARMS}
    paired_effects = defaultdict(Counter)
    stage_pairs = defaultdict(dict)
    for ident, row in observations.items():
        gold, key = formal[ident], keys[ident]
        if row["prompt_sha256"] != gold["prompt_sha256"]:
            raise ValueError(f"prompt SHA mismatch: {ident}")
        arms = row["arms"]
        if set(arms) != set(ARMS):
            raise ValueError(f"wrong arm inventory: {ident}")
        natural = arms["natural"]
        record = natural["record"]
        if record is not None and not valid_record(record):
            raise ValueError(f"malformed natural record: {ident}")
        for arm, item in arms.items():
            if item["specialist"] not in (
                "true",
                "false",
                "unknown",
                None,
            ) or not isinstance(item["answer"], str):
                raise ValueError(f"malformed output: {ident}/{arm}")
            outputs[arm].append({"id": ident, "answer": item["answer"]})
        if arms["gold_verdict"]["specialist"] != key["verdict"]:
            raise ValueError(f"incorrect injected verdict: {ident}")
        checks = {
            "parsed": record is not None,
            "correct_target": record is not None
            and record["target"] == gold["record"]["target"],
            "correct_evidence": record is not None
            and all(
                record[field] == gold["record"][field] for field in ("entries", "blank")
            ),
            "correct_threshold": record is not None
            and record["threshold"] == gold["record"]["threshold"],
            "exact_record": record == gold["record"],
            "record_implies_gold": record is not None
            and decide(record) == key["verdict"],
            "natural_specialist_correct": natural["specialist"] == key["verdict"],
            "specialist_matches_own_record": record is not None
            and natural["specialist"] == decide(record),
            "gold_record_specialist_correct": arms["gold_record"]["specialist"]
            == key["verdict"],
        }
        first = (
            "formal_record"
            if not checks["exact_record"]
            else (
                "specialist"
                if not checks["natural_specialist_correct"]
                else (
                    "surface"
                    if normalized(natural["answer"]) != key["label"]
                    else "all_exact"
                )
            )
        )
        group = (key["group_id"], key["language"], key["layout"])
        stage_pairs[group][key["verdict"]] = checks
        for bucket in ("all", key["language"], key["verdict"]):
            stages[bucket].update(rows=1, **checks)
            stages[bucket][f"first/{first}"] += 1
        initial = normalized(natural["answer"])
        for arm in ("gold_record", "gold_verdict"):
            intervened = normalized(arms[arm]["answer"])
            paired_effects[arm].update(
                rows=1,
                changed=intervened != initial,
                recovered=initial != key["label"] and intervened == key["label"],
                regressed=initial == key["label"] and intervened != key["label"],
            )
    gold_checks = (
        "correct_target",
        "exact_record",
        "record_implies_gold",
        "natural_specialist_correct",
        "gold_record_specialist_correct",
    )
    triplets = {
        field: sum(
            all(row[field] for row in cell.values()) for cell in stage_pairs.values()
        )
        for field in gold_checks
    }
    return {
        "stage_rows": stages,
        "stage_triplets": triplets,
        "paired_response_effects": paired_effects,
        "end_to_end": {
            arm: score(list(keys.values()), values) for arm, values in outputs.items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("export")
    build.add_argument("--out", type=Path, required=True)
    run = commands.add_parser("score")
    run.add_argument("--receipt", type=Path, required=True)
    run.add_argument("--formal", type=Path, default=HERE / "trace" / "formal-records.jsonl.gz")
    args = parser.parse_args()
    if args.command == "export":
        export(args.out)
    else:
        report = evaluate(json.loads(args.receipt.read_text()), args.formal)
        print(json.dumps(report, sort_keys=True, indent=2))
