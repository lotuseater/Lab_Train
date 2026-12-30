"""Check serialized artifacts against independent signed-column arithmetic."""
import gzip
import hashlib
import json
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from build import write

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def read(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def canonical(events):
    direct = tuple(map(tuple, events))
    flipped = tuple((kind, 1 - who, n) for kind, who, n in direct)
    return min(direct, flipped[1::-1] + flipped[2:])


def source_shapes():
    base = ROOT.parent / "reasoning-formal-curve-20261225"
    shapes, provenance, source_names = set(), {}, set()
    for bank in ("w72", "w72-longmix/data", "w72-long-count-supplement/data"):
        for path in sorted((base / bank).glob("*.jsonl.gz")):
            if path.name.endswith(("input.jsonl.gz", "key.jsonl.gz")):
                continue
            rows = read(path)
            counts = 0
            for row in rows:
                stmts = row.get("statements")
                if row.get("subject") != "counts" or not stmts or stmts[1][0] != "c_start":
                    continue
                names = {a["who"]: i for i, (_, a) in enumerate(stmts[:2])}
                if len(names) != 2 or any(a["who"] not in names or a.get("other", a["who"]) not in names for _, a in stmts):
                    continue
                events = [(kind, names[a["who"]], a["n"]) for kind, a in stmts]
                shapes.add(canonical(events))
                counts += 1
                if bank in ("w72", "w72-longmix/data") and path.name == "train.jsonl.gz":
                    source_names.update(names)
            if counts:
                provenance[str(path.relative_to(base))] = counts
    return shapes, provenance, source_names


def columns(events, target):
    signed = [n if who == target and kind in {"c_start", "c_find"}
              else -n if who == target else n if kind == "c_give" else 0
              for kind, who, n in events]
    return sum(signed), sum(bool(n) for n in signed[2:])


def check():
    source, compared, seen_names = source_shapes()
    worlds = {r["world_id"]: r for r in read(DATA / "held-worlds.jsonl.gz")}
    reserved = read(DATA / "reserved-fingerprints.jsonl.gz")
    native = {r["id"]: r for r in read(DATA / "held.jsonl.gz")}
    assert len(worlds) == 256 and len(reserved) == 128 and len(native) == 2048 and compared
    fingerprints = [r["semantic_sha256"] for r in [*worlds.values(), *reserved]]
    assert len(set(fingerprints)) == 384
    assert all(canonical(r["events"]) not in source for r in worlds.values())
    assert set(fingerprints).isdisjoint(hashlib.sha256(json.dumps(s).encode()).hexdigest() for s in source)
    for row in worlds.values():
        assert row["answers"][0] != row["answers"][1]
        for actor in range(2):
            assert columns(row["events"], actor) == (row["answers"][actor], row["relevant_updates"][actor])
    language_prompts = {}
    for lang in ("en", "uk"):
        pairs = defaultdict(list)
        inputs = read(DATA / f"held-{lang}-input.jsonl.gz")
        keys = read(DATA / f"held-{lang}-key.jsonl.gz")
        language_prompts[lang] = {r["prompt"] for r in inputs}
        assert len(inputs) == len(keys) == len(language_prompts[lang]) == 2048
        assert len({r["id"] for r in inputs}) == 2048
        groups = Counter()
        for item, key in zip(inputs, keys, strict=True):
            assert set(item) == {"id", "world_id", "variant_id", "question_id", "question_start",
                                 "question_end", "prompt"}
            assert all(key[k] == v for k, v in item.items() if k != "prompt")
            payload = item["prompt"].encode()
            start, end = item["question_start"], item["question_end"]
            prefix, query = payload[:start].decode(), payload[start:end].decode()
            assert prefix.endswith("\n") and query.endswith("?")
            expected = worlds[item["world_id"]]
            assert key["answer"] == str(expected["answers"][key["target"]])
            assert key["relevant_updates"] == expected["relevant_updates"]
            groups[item["world_id"]] += 1
            # Parse named participants and numbers from each ordinary-language sentence.
            delimiters = native[item["id"].replace("/uk/", "/en/")]["statement_ends"] if lang == "en" else None
            clauses = prefix.rstrip("\n").split(". ")
            assert len(clauses) == len(expected["events"])
            roster = []
            for clause in clauses[:2]:
                roster.append(re.findall(r"[A-ZА-ЯІЇЄҐ][a-zа-яіїєґ]+", clause)[1])
            if key["introduction_order"]:
                roster.reverse()
            assert [name in query for name in roster] == [key["target"] == i for i in range(2)]
            if lang == "en":
                assert (set(roster) <= seen_names) == (key["name_condition"] == "familiar")
                if key["name_condition"] == "novel":
                    assert set(roster).isdisjoint(seen_names)
            expected_events = expected["events"]
            if key["introduction_order"]:
                expected_events = expected_events[1::-1] + expected_events[2:]
            for slot, (clause, (kind, who, n)) in enumerate(zip(clauses, expected_events, strict=True)):
                assert [int(value) for value in re.findall(r"\d+", clause)] == [n]
                assert re.search(rf"\b{roster[who]}\b", clause)
                assert (roster[1-who] in clause) == (kind == "c_give")
                words = (("found", "picked up"), ("lost", "mislaid"), ("handed", "passed along")) if lang == "en" else (
                    ("знаходить", "поповнює"), ("губить", "не може знайти"), ("передає", "віддає"))
                if slot >= 2:
                    assert any(word in clause for word in dict(zip(("c_find", "c_lose", "c_give"), words))[kind])
                if delimiters is not None:
                    begin = 0 if slot == 0 else delimiters[slot-1] + 1
                    assert payload[begin:delimiters[slot]].decode() == clause.rstrip(".") + "."
            pairs[item["variant_id"]].append((prefix, query, key["answer"]))
            if lang == "en":
                row = native[item["id"]]
                assert row["prompt"] == item["prompt"] and row["answer"] == key["answer"]
                assert row["formal"].endswith(" => " + key["answer"] + ".")
        assert len(pairs) == 1024 and set(groups.values()) == {8}
        for ((a, q1, x), (b, q2, y)) in pairs.values():
            assert a == b and q1 != q2 and x != y
    with tempfile.TemporaryDirectory() as temp:
        write(Path(temp))
        for path in DATA.iterdir():
            assert path.read_bytes() == (Path(temp) / path.name).read_bytes(), path
    print(json.dumps({"compared_source_rows": compared, "legacy_numeric_shapes": len(source),
                      "exact_matches": 0, "held_worlds": len(worlds), "reserved_worlds": len(reserved),
                      "held_rows_by_language": {k: len(v) for k, v in language_prompts.items()}}, indent=2))


if __name__ == "__main__":
    check()
