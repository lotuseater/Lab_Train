"""Board 11351: group-removal counterfactual and exact source-world lineage."""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import FIXTURES, NEAR, digest, json_lines, normalize, read_logic
from verify import evidence


def raw_integers(text):
    """Digit-run screen, including runs the Native parser never exposes."""
    return [digits.lstrip("0") for digits in re.findall(r"[0-9]+", text)]


def above(digits):
    return len(digits) > 7 or (len(digits) == 7 and digits > "1000000")


def native_hits(path):
    with path.open(newline="") as stream:
        result = {}
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["id"] in result:
                raise ValueError("duplicate reader ID")
            result[row["id"]] = row
        return result


def balance(rows, bad_groups):
    before_topic, after_topic = Counter(), Counter()
    before_lang, after_lang = Counter(), Counter()
    for row in rows:
        before_topic[row["topic"]] += 1
        before_lang[row["language"]] += 1
        if row["group_id"] not in bad_groups:
            after_topic[row["topic"]] += 1
            after_lang[row["language"]] += 1
    before_n, after_n = sum(before_topic.values()), sum(after_topic.values())
    return {
        "groups_removed": len(bad_groups), "rows_removed": before_n-after_n,
        "topics": {name: {"before": n, "after": after_topic[name],
                          "share_delta_pp": round(100*(after_topic[name]/after_n - n/before_n), 5)}
                   for name, n in sorted(before_topic.items())},
        "language_before": dict(before_lang), "language_after": dict(after_lang),
    }


def summarize(pack, exclusions, native, hits):
    assert native["pack_sha256"] == digest(pack.read_bytes())
    rows = json_lines(pack)
    active = [row for row in rows if row["id"] not in exclusions]
    by_id = {row["id"]: row for row in active}
    assert len(active) == len(by_id) == native["rows"] - native["excluded"]
    assert not native["layout_skips"] and not native["text_skips"]
    assert hits.keys() <= by_id.keys()
    raw, raw_live, raw_groups = Counter(), Counter(), set()
    for row in rows:
        runs = raw_integers(row["prompt"] + "\n" + row["response"])
        gt = any(map(above, runs))
        ge = gt or "1000000" in runs
        raw.update({"gt": gt, "ge": ge})
        if row["id"] in by_id:
            raw_live.update({"gt": gt, "ge": ge})
            if ge:
                raw_groups.add(row["group_id"])
    statement_rows = [row for row in hits.values() if int(row["statement_max"]) >= 1_000_000]
    assert len(statement_rows) == native["statement_ge_1m"]
    assert sum(int(r["statement_max"]) > 1_000_000 for r in hits.values()) == native["statement_gt_1m"]
    assert sum(int(r["question_max"]) >= 1_000_000 for r in hits.values()) == native["question_ge_1m"]
    for key, row in hits.items():
        assert [row["group"], row["topic"], row["language"]] == [
            by_id[key][x] for x in ("group_id", "topic", "language")]
    bad_groups = {row["group"] for row in statement_rows}
    retained = [row for row in active if row["group_id"] not in bad_groups]
    assert not {r["id"] for r in retained}.intersection(r["id"] for r in statement_rows)
    return {
        "raw_digit_runs_prompt_or_response": {"all": dict(raw), "eligible": dict(raw_live)},
        "native_512": native,
        "native_statement_hits_by_topic": dict(Counter(row["topic"] for row in statement_rows)),
        "native_statement_witness_counts": {
            str(value): sum(int(row["statement_max"]) == value for row in statement_rows)
            for value in (1_000_000, 314_643_003)
        },
        "native_statement_groups_counterfactual": balance(active, bad_groups),
        "raw_any_field_groups_counterfactual": balance(active, raw_groups),
    }


def group_proof(source, baseline, treatment):
    teacher, held, _ = read_logic(source)
    teacher_by_id = {r["id"]: r for r in teacher}
    held_ids = {r["id"] for r in held}
    held_worlds = {r["group_id"] for r in held}
    held_prompts = {normalize(r["prompt"]) for r in held}
    held_evidence = evidence(source, train=False)
    train_evidence = evidence(source, train=True)
    assert held_evidence.isdisjoint(train_evidence)
    labels = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*-?[0-9]{3,}")
    def anchors(text):
        return set(labels.findall(text.casefold()))
    held_anchor_sets = [anchors(text) for text in held_evidence]
    assert all(held_anchor_sets)
    held_anchors = set.union(*held_anchor_sets)
    assert held_anchors.isdisjoint(set.union(*(anchors(text) for text in train_evidence)))
    topics21 = json_lines(baseline)
    anchor_hits = sum(not held_anchors.isdisjoint(anchors(row["prompt"])) for row in topics21)
    assert anchor_hits == 0
    old_ids = {row["id"] for row in topics21}
    old_groups = {row["group_id"] for row in topics21}
    worlds, seen_rows, used = set(), set(), Counter()
    for row in json_lines(treatment):
        if row["id"] in old_ids:
            assert row["group_id"] in old_groups
            assert normalize(row["prompt"]) not in held_prompts
            assert held_evidence.isdisjoint(normalize(line) for line in row["prompt"].splitlines())
            continue
        doc = row["id"].split("/", 2)[2]
        assert doc not in held_ids and doc in teacher_by_id
        original = teacher_by_id[doc]
        assert original["prompt"] == row["prompt"] and original["response"] == row["response"]
        assert normalize(row["prompt"]) not in held_prompts
        worlds.add(original["group_id"])
        seen_rows.add(doc)
        used[doc.split("/", 1)[0]] += 1
    assert seen_rows == teacher_by_id.keys()
    assert worlds.isdisjoint(held_worlds)
    return {
        "training_worlds_by_bank": dict(Counter(w.split("/",1)[0] for w in sorted(worlds))),
        "held_worlds_by_bank": dict(Counter(w.split("/",1)[0] for w in sorted(held_worlds))),
        "training_world_ids_sha256": digest("\n".join(sorted(worlds)).encode()),
        "held_world_ids_sha256": digest("\n".join(sorted(held_worlds)).encode()),
        "world_intersection": 0, "held_prompt_matches": 0, "exact_held_evidence_matches": 0,
        "held_evidence_with_numbered_anchors": len(held_anchor_sets),
        "distinct_held_numbered_anchors": len(held_anchors),
        "topics21_prompt_rows_with_held_anchor": anchor_hits,
        "used_teacher_ids": len(seen_rows), "used_teacher_rows_by_bank": dict(used),
        "scope": "Exact source lineage and normalized evidence; unrelated legacy topics21 rows lack a shared semantic-world key.",
    }


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--source", type=Path, required=True)
    cli.add_argument("--fixtures", type=Path, required=True)
    cli.add_argument("--native-output", type=Path, required=True)
    opt = cli.parse_args()
    mixed = opt.root / "mixed-topic-27b"
    base = mixed / "replay-21topic-20261225"
    treatment = mixed / "replay-21topic-logic-quarter-20261230/data/train.jsonl.gz"
    paths = [base / NEAR, *(opt.fixtures / f"{name}.jsonl" for name in FIXTURES)]
    ex = {row["id"] for path in paths for row in json_lines(path)}
    inputs = {"baseline": base / "train.jsonl.gz", "logic": treatment}
    report = {}
    for name, pack in inputs.items():
        native = json.loads((opt.native_output / f"11351-{name}.native.json").read_bytes())
        hits = native_hits(opt.native_output / f"11351-{name}.hits.tsv")
        report[name] = summarize(pack, ex, native, hits)
    report["group_proof"] = group_proof(opt.source, inputs["baseline"], treatment)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
