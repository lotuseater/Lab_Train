"""Audit actual output rows against the original topics21 and teacher documents."""
import argparse
import gzip
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from build import BANKS, FIXTURES, NEAR, build, data_dir, digest, json_lines, normalize, read_logic

HERE = Path(__file__).resolve().parent


def evidence(source, train):
    all_prefixes = set()
    for number in BANKS:
        if train:
            pattern = "train-*.jsonl"
        else:
            pattern = "held-[0-9]*.jsonl" if number == 360 else "held-input-*.jsonl"
        for shard in data_dir(source, number).glob(pattern):
            for row in json_lines(shard):
                if number == 360:
                    literals = [row["prompt"].split("\n", 1)[0]]
                elif number == 377:
                    literals = [v["prefix"] for v in row["variants"]]
                else:
                    literals = [row["prefix"]]
                all_prefixes.update(map(normalize, literals))
    return all_prefixes


def verify(root, source, fixtures, data):
    cfg = json.loads((data / "MANIFEST.json").read_bytes())
    base = root / "mixed-topic-27b/replay-21topic-20261225"
    old_file, new_file = base / "train.jsonl.gz", data / "train.jsonl.gz"
    assert digest(old_file.read_bytes()) == cfg["base_sha256"]
    assert digest(new_file.read_bytes()) == cfg["file_sha256"]
    assert (data / NEAR).read_bytes() == (base / NEAR).read_bytes()
    exclusions = {r["id"] for p in [base / NEAR, *(fixtures / f"{n}.jsonl" for n in FIXTURES)]
                  for r in json_lines(p)}
    teacher, held, pins = read_logic(source)
    assert pins == cfg["sources"]
    source_rows = {r["id"]: r for r in teacher}
    held_prompts = {normalize(r["prompt"]) for r in held}
    held_evidence = evidence(source, train=False)
    assert held_evidence.isdisjoint(evidence(source, train=True))
    base_topics, treatment_topics, strata = Counter(), Counter(), Counter()
    assert len({normalize(r["prompt"]) for r in teacher}) == len(teacher)
    new_ids, teacher_counts = set(), Counter()
    groups, changed_groups = defaultdict(list), defaultdict(list)
    old_languages, new_languages = Counter(), Counter()
    with gzip.open(old_file, "rb") as old, gzip.open(new_file, "rb") as new:
        for index, (a, b) in enumerate(zip(old, new, strict=True)):
            old_row, row = json.loads(a), json.loads(b)
            assert row["id"] not in new_ids and normalize(row["prompt"]) not in held_prompts
            new_ids.add(row["id"])
            if not row["id"].startswith("topics21-logic-quarter/"):
                assert held_evidence.isdisjoint(map(normalize, row["prompt"].splitlines()))
            assert row["group_id"] == old_row["group_id"] and row["language"] == old_row["language"]
            if old_row["id"] in exclusions:
                assert a == b
                continue
            groups[row["group_id"]].append(row["id"])
            base_topics[old_row["topic"]] += 1
            treatment_topics[row["topic"]] += 1
            old_languages[old_row["language"]] += 1
            new_languages[row["language"]] += 1
            if a == b:
                continue
            prefix = f"topics21-logic-quarter/{index:05d}/"
            assert row["id"].startswith(prefix)
            source_id = row["id"][len(prefix):]
            orig = source_rows[source_id]
            assert row == dict(orig, id=row["id"], group_id=row["group_id"])
            teacher_counts[source_id] += 1
            parts = source_id.split("/")
            connective = "/".join(parts[-2:]) if parts[0] == "lt377" else parts[-1]
            strata["/".join((parts[0], row["language"], connective, row["response"]))] += 1
            changed_groups[row["group_id"]].append(row["id"])
    assert len(new_ids) == cfg["rows"] and old_languages == new_languages
    assert base_topics.keys() <= treatment_topics.keys()
    assert set(teacher_counts) == set(source_rows)
    assert all(groups[group] == ids for group, ids in changed_groups.items())
    assert sum(teacher_counts.values()) * 4 == sum(old_languages.values()) == cfg["eligible_rows"]
    assert len(changed_groups) == round(len(groups) / 4) == cfg["replaced_groups"]
    with tempfile.TemporaryDirectory() as temp:
        build(root, source, fixtures, Path(temp))
        assert all(p.read_bytes() == (Path(temp) / p.name).read_bytes()
                   for p in data.iterdir() if p.name != "TOKEN-AUDIT.json")
    print(json.dumps({"matched_groups":len(changed_groups), "replaced_rows":sum(teacher_counts.values()),
                      "held_rows":len(held), "held_evidence_forms":len(held_evidence), "exact_evidence_overlap":0,
                      "language_counts":new_languages, "baseline_topics":dict(sorted(base_topics.items())),
                      "treatment_topics":dict(sorted(treatment_topics.items())),
                      "teacher_bank_language_connective_gold":dict(sorted(strata.items())), "byte_rebuild":True}, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--source", type=Path)
    cli.add_argument("--fixtures", type=Path, required=True)
    args = cli.parse_args()
    verify(args.root, args.source or args.root, args.fixtures, HERE / "data")
