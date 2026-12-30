"""Audit persisted prefixes, paired interventions and gold independently."""
import argparse
import gzip
import hashlib
import json
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from build import build

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PATTERNS = {
    "en": (r"adds|puts|returns|leaves", r"loses|uses|takes|picks out",
           r"moves|shift|receives", r"without|leaving every|no cards"),
    "uk": (r"додає|кладуть ще|повертає|залишає", r"викидають|беруть|виймають|забирає",
           r"перекладає|перекладають|переміщує|поповнюється", r"лишаючи|не чіпаючи|лишаються"),
}
OPS = ("gain", "lose", "move", "idle")


def rows(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def read_text(writer, key):
    """Read numeric event fields from the text independently of the renderer."""
    names = key["entities"]
    lines = writer["context"].split("\n")
    quantities = [int(n) for n in re.findall(r"\d+", lines[0])]
    assert len(quantities) == 2 and lines[0].find(names[0]) < lines[0].find(names[1])
    events = [["start", *quantities]]
    for line in lines[1:]:
        matched = [op for op, pat in zip(OPS, PATTERNS[writer["lang"]], strict=True) if re.search(r"\b(?:" + pat + r")\b", line)]
        assert len(matched) == 1, line
        op = matched[0]
        found_names = [i for i, name in enumerate(names) if name in line]
        numbers = [int(n) for n in re.findall(r"\d+", line)]
        if op == "idle":
            assert not numbers and not found_names
            events.append([op, 0, 0])
        else:
            assert len(numbers) == 1 and len(found_names) == (2 if op == "move" else 1)
            if op == "move":
                # The fourth wording leads with the destination.
                from_first_name = not ("receives" in line or line.startswith("Кошик "))
                earlier = min(found_names, key=lambda i: line.find(names[i]))
                who = earlier if from_first_name else 1 - earlier
            else:
                who = found_names[0]
            events.append([op, who, numbers[0]])
    return events


def prefix_sums(events):
    def delta(op, who, n, actor):
        if op == "move":
            return -n if who == actor else n
        if who != actor or op == "idle":
            return 0
        return n if op == "gain" else -n

    initial = events[0][1:]
    return [[initial[j] + sum(delta(*event, j) for event in events[1:i+1]) for j in range(2)]
            for i in range(len(events))]


def shape(events):
    start = events[0][1:]
    transitions = tuple((op, who, n) for op, who, n in events[1:] if op != "idle")
    return min((tuple(start), transitions),
               (tuple(reversed(start)), tuple((op, 1-who, n) for op, who, n in transitions)))


def reference_shapes(repo):
    refs = {
        "w72": ("train", "dev", "words", "long", "held_all", "other", "digits"),
        "w72-longmix/data": ("train", "long2"),
        "w72-long-count-supplement/data": ("train", "dev", "held"),
    }
    inputs = set()
    kinds = {"c_find": "gain", "c_lose": "lose", "c_give": "move"}
    base = repo / "reasoning-formal-curve-20261225"
    for bank, splits in refs.items():
        for split in splits:
            for row in rows(base / bank / (split + ".jsonl.gz")):
                if row["subject"] != "counts" or row["statements"][1][0] != "c_start":
                    continue
                stmt = row["statements"]
                roster = {a["who"]: i for i, (_, a) in enumerate(stmt[:2])}
                if len(roster) != 2 or any(op not in kinds or a["who"] not in roster or
                    a.get("other", a["who"]) not in roster for op, a in stmt[2:]):
                    continue
                events = [["start", *(a["n"] for _, a in stmt[:2])]]
                events.extend([kinds[op], roster[a["who"]], a["n"]] for op, a in stmt[2:])
                inputs.add(shape(events))
    for row in rows(repo / "reasoning-count-question-switch-20261230/data/held-worlds.jsonl.gz"):
        src = row["events"]
        inputs.add(shape([["start", src[0][2], src[1][2]]] + [
            [kinds[op], who, n] for op, who, n in src[2:]]))
    return inputs


def check(reference):
    used, report = set(), {}
    manifest = json.loads((DATA / "MANIFEST.json").read_text())
    for name, entry in manifest["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == entry["sha256"]
        assert len(rows(DATA / name)) == entry["rows"]
    for split in ("train", "held"):
        world_data, counts = defaultdict(dict), Counter()
        streams = [rows(DATA / f"{split}-{part}.jsonl.gz") for part in ("writer-input", "queries", "key")]
        for writer, reader, key in zip(*streams, strict=True):
            assert set(writer) == {"id", "world_id", "lang", "context", "sentence_ends"}
            assert writer["id"] == reader["id"] == key["id"]
            assert writer["world_id"] == reader["world_id"] == key["world_id"]
            assert writer["lang"] == reader["lang"] == key["lang"]
            events = read_text(writer, key)
            assert events == key["events"]
            states = prefix_sums(events)
            assert states == key["state"] and min(min(s) for s in states) >= 0
            assert key["running"] == [f"{a} | {b}" for a, b in states]
            encoded = writer["context"].encode()
            pos = 0
            lines = writer["context"].splitlines()
            for end, line in zip(writer["sentence_ends"], lines, strict=True):
                assert encoded[pos:end].decode() == line
                pos = end + 1
            assert pos == len(encoded) + 1
            assert len(reader["queries"]) == len(key["query_answers"]) == 2
            for i, (q, gold) in enumerate(zip(reader["queries"], key["query_answers"], strict=True)):
                assert q["id"] == gold["id"] and gold["answer"] == str(states[-1][i])
                assert key["entities"][i] in q["text"] and key["entities"][1-i] not in q["text"]
            assert states[-1][0] != states[-1][1]
            assert (key["lang"], key["edit"]) not in world_data[key["world_id"]]
            world_data[key["world_id"]][key["lang"], key["edit"]] = (lines, key)
            counts["prefix_states"] += len(states)
        for variants in world_data.values():
            assert len(variants) == 4
            for mode in ("base", "edit"):
                en, uk = (variants[lang, mode][1] for lang in ("en", "uk"))
                assert en["events"] == uk["events"] and en["state"] == uk["state"]
                key = shape(en["events"])
                assert key not in used and key not in reference
                used.add(key)
            for lang in ("en", "uk"):
                a, b = variants[lang, "base"], variants[lang, "edit"]
                edited = a[1]["edited_sentence"] - 1
                assert 1 < edited < len(a[0])-1
                assert [i for i, (x, y) in enumerate(zip(a[0], b[0], strict=True)) if x != y] == [edited]
                assert a[1]["state"][:edited] == b[1]["state"][:edited]
                assert all(abs(x-y) == 1 for xs, ys in zip(a[1]["state"][edited:], b[1]["state"][edited:], strict=True)
                           for x, y in zip(xs, ys, strict=True))
                for i, event in enumerate(a[1]["events"]):
                    if event[0] == "idle":
                        assert a[1]["state"][i-1] == a[1]["state"][i]
            key = variants["en", "base"][1]
            assert key["family"] in ((0, 1) if split == "train" else (2, 3))
            counts["/".join((key["length_band"], key["initial_stock"]))] += 1
        assert len(world_data) == manifest["splits"][split]["worlds"]
        report[split] = dict(counts, worlds=len(world_data), contexts=len(streams[0]), questions=2*len(streams[0]))
    with tempfile.TemporaryDirectory() as directory:
        build(Path(directory))
        for path in DATA.iterdir():
            assert path.read_bytes() == (Path(directory) / path.name).read_bytes(), path
    return dict(report, reference_shapes=len(reference), overlap=0, byte_rebuild=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--reference-root", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(check(reference_shapes(args.reference_root)), indent=2, sort_keys=True))
