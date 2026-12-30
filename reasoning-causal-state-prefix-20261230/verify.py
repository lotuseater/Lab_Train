"""Independent text decoding and prefix algebra for both renderings."""
import gzip
import hashlib
import itertools
import json
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from build import build

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESTORE = {
    "en": r"opening room|opening settings|restores the original order",
    "uk": r"початкових кімнат|початкові налаштування|відновлює початковий порядок",
}
IDLE = {
    "en": r"stays put|nobody moves|without pressing|stays as it was|keeps its order|stays as it is",
    "uk": r"лишаються на місцях|ніхто не переходить|не натискаючи|не змінюється|лишається без змін",
}
ACTION = {
    "en": {"places": r"swap rooms|trades rooms", "lamps": r"presses the switches|reverses the setting",
           "order": r"trade places|exchanges the boarding positions"},
    "uk": {"places": r"міняються кімнатами|обмінюються кімнатами",
           "lamps": r"натискає вимикачі|на протилежний",
           "order": r"міняються місцями|міняє місцями"},
}


def rows(name):
    with gzip.open(DATA / name, "rt") as stream:
        return [json.loads(line) for line in stream]


def decode(writer, key):
    raw = writer["context"].encode()
    ends = writer["sentence_ends"]
    lines = [raw[start:end].decode() for start, end in zip([0] + [x+1 for x in ends[:-1]], ends, strict=True)]
    assert lines == writer["context"].splitlines() and ends[-1] == len(raw)
    assert all(line.endswith(".") and line.count(".") == 1 for line in lines)
    domain, lang = writer["domain"], writer["lang"]
    names, values = key["entities"], key["values"]
    first = lines[0].split(": ", 1)[1].removesuffix(".")
    if domain == "order":
        initial = [first.split(", ").index(name) for name in names]
    else:
        assignments = dict(entry.split(" — ") for entry in first.split("; "))
        assert set(assignments) == set(names)
        initial = [values.index(assignments[name]) for name in names]
    events = []
    for line in lines[1:]:
        patterns = {"restore": RESTORE[lang], "idle": IDLE[lang], "apply": ACTION[lang][domain]}
        matched = [op for op, regex in patterns.items() if re.search(regex, line)]
        pictured = [i for i, name in enumerate(names) if re.search(rf"\b{re.escape(name)}\b", line)]
        assert len(matched) == 1, line
        assert len(pictured) == (2 if matched[0] == "apply" else 0)
        events.append([matched[0], pictured])
    return initial, events, lines


def independently_read(domain, initial, events):
    history = [initial]
    for k in range(len(events)):
        reset = max((i for i, (op, _) in enumerate(events[:k+1]) if op == "restore"), default=-1)
        effects = [pair for op, pair in events[reset+1:k+1] if op == "apply"]
        if domain == "lamps":
            history.append([(value + sum(entity in pair for pair in effects)) % 2
                            for entity, value in enumerate(initial)])
        else:
            eventual = []
            for entity in range(3):
                source = entity
                for a, b in reversed(effects):
                    if source in (a, b):
                        source = a+b-source
                eventual.append(initial[source])
            assert sorted(eventual) == [0, 1, 2]
            history.append(eventual)
    return history


def novelty(domain, initial, events):
    # Normalize names in every possible order, dropping identity operations.
    alternatives = []
    for ordering in itertools.permutations(range(3)):
        alternatives.append((tuple(initial[i] for i in ordering),
            tuple((op, tuple(j for j, old in enumerate(ordering) if old in pair))
                  for op, pair in events if op != "idle")))
    return domain, min(alternatives)


def check():
    manifest = json.loads((DATA / "MANIFEST.json").read_text())
    for file, desc in manifest["files"].items():
        assert hashlib.sha256((DATA / file).read_bytes()).hexdigest() == desc["sha256"]
        assert len(rows(file)) == desc["rows"]
    seen, report, training_names = set(), {}, set()
    for split in ("train", "held"):
        groups = defaultdict(dict)
        counts = Counter()
        records = [rows(f"{split}-{suffix}.jsonl.gz") for suffix in ("writer-input", "queries", "key")]
        for writer, reader, key in zip(*records, strict=True):
            assert set(writer) == {"id", "world_id", "lang", "domain", "context", "sentence_ends"}
            for field in ("id", "world_id", "lang", "domain"):
                assert writer[field] == reader[field] == key[field]
            if split == "train":
                training_names.update(key["entities"])
            else:
                assert training_names.isdisjoint(key["entities"])
            init, events, lines = decode(writer, key)
            assert events == key["events"]
            trace = independently_read(writer["domain"], init, events)
            assert trace == key["state"]
            names, words = key["entities"], key["values"]
            assert key["running"] == [" | ".join(words[i] for i in state) for state in trace]
            assert sum(op == "idle" for op, _ in events) == 1
            for i, (op, _) in enumerate(events):
                if op == "idle":
                    assert trace[i] == trace[i+1]
            final = trace[-1]
            first, second = (g["answer"] for g in key["query_answers"])
            assert [q["id"] for q in reader["queries"]] == [q["id"] for q in key["query_answers"]]
            assert len({q["text"] for q in reader["queries"]}) == 2
            if writer["domain"] == "places":
                assert (first, second) == (words[final[0]], words[final[1]])
                assert all(name in q["text"] for name, q in zip(names[:2], reader["queries"], strict=True))
            elif writer["domain"] == "order":
                assert (final[names.index(first)], final[names.index(second)]) == (0, 2)
            else:
                empty = "none" if key["lang"] == "en" else "жодна"
                assert set(first.split(", ") if first != empty else []) == {names[i] for i in range(3) if final[i]}
                truth = ("no", "yes") if key["lang"] == "en" else ("ні", "так")
                assert second == truth[final[0]] and names[0] in reader["queries"][1]["text"]
            ident = writer["lang"], key["variant"]
            assert ident not in groups[writer["world_id"]]
            groups[writer["world_id"]][ident] = (lines, key)
            counts["prefix_states"] += len(trace)
        for group in groups.values():
            assert len(group) == 4
            for variant in ("base", "edit"):
                a, b = (group[lang, variant][1] for lang in ("en", "uk"))
                assert a["state"] == b["state"] and a["events"] == b["events"]
                canon = novelty(a["domain"], a["state"][0], a["events"])
                assert canon not in seen
                seen.add(canon)
            for lang in ("en", "uk"):
                a, b = group[lang, "base"], group[lang, "edit"]
                edit = a[1]["edited_sentence"]-1
                reset = a[1]["reset_sentence"]
                assert [i for i, (x, y) in enumerate(zip(a[0], b[0], strict=True)) if x != y] == [edit]
                unequal = [i for i, (x, y) in enumerate(zip(a[1]["state"], b[1]["state"], strict=True)) if x != y]
                assert unequal == list(range(edit, reset-1 if reset else len(a[0])))
                if reset:
                    assert a[1]["state"][reset-1] == a[1]["state"][0]
            key = group["en", "base"][1]
            counts["/".join((key["domain"], key["length_band"], key["condition"]))] += 1
        assert len(groups) == 12 * manifest["worlds_per_cell"][split]
        assert all(n == manifest["worlds_per_cell"][split] for name, n in counts.items() if "/" in name)
        report[split] = dict(counts, worlds=len(groups), contexts=len(records[0]), questions=2*len(records[0]))
    with tempfile.TemporaryDirectory() as directory:
        build(Path(directory))
        for path in DATA.iterdir():
            assert path.read_bytes() == (Path(directory) / path.name).read_bytes()
    return dict(report, byte_rebuild=True, distinct_world_variants=len(seen))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, sort_keys=True))
