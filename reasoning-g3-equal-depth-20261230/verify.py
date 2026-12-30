"""Independently parse the bilingual records, solve, and bound shortcut accuracy."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

N = r"([A-Za-z]+)"
T = r"([a-z]+)"
PATTERNS = {
    "en": (rf"{N} is enrolled under the {T} label\.",
           rf"Whoever carries the {T} label (carries|lacks) the {T} label\.",
           rf"Does {N} carry the {T} label\?"),
    "uk": (rf"У списку {N} має мітку {T}\.",
           rf"Кожен із міткою {T} (має|не має) мітку {T}\.",
           rf"Чи має {N} мітку {T}\?"),
}


def load(dir, stem):
    return list(map(json.loads, gzip.decompress((dir / f"{stem}.jsonl.gz").read_bytes()).splitlines()))


def check(row):
    lang = row["wording"]["language"]
    fact, rule, question = PATTERNS[lang]
    prompt = row["prompt"].encode()
    records, clauses, start = [], [], 0
    for stop in row["statement_ends"]:
        text = prompt[start:stop].decode().strip()
        clauses.append(text)
        if match := re.fullmatch(fact, text):
            name, root = match.groups()
            records.append(["r_fact", {"who": name, "trait": root}])
        else:
            a, sign, b = re.fullmatch(rule, text).groups()
            records.append(["r_ifnot" if sign in ("lacks", "не має") else "r_if",
                            {"trait": a, "trait2": b}])
        start = stop
    person, goal = re.fullmatch(question, prompt[start:row["question_end"]].decode().strip()).groups()
    assert row["question"] == ["q_logic", {"who": person, "trait": goal}]
    assert row["statements"] == records
    assert prompt[row["question_end"]:].decode() == ("\nAnswer:" if lang == "en" else "\nВідповідь:")
    form = "; ".join(f"{op}({', '.join(fields.values())})" for op, fields in [*records, ["q_logic", {"who": person, "trait": goal}]])
    assert row["formal"] == form + " => " + row["answer"] + "."
    edges = {f["trait"]: (f["trait2"], op == "r_ifnot") for op, f in records[2:]}
    assert len(edges) == len(records) - 2
    roots = {f["who"]: f["trait"] for op, f in records[:2] if op == "r_fact"}
    assert len(roots) == 2
    seen, terminal = set(), {}
    for who, root in roots.items():
        current, depth = root, 0
        while current in edges:
            assert current not in seen
            seen.add(current)
            current, negative = edges[current]
            depth += 1
            if current in edges:
                assert not negative, "an internal implication cannot deny the next antecedent"
        assert current not in seen and depth == row["depth"]
        seen.add(current)
        terminal[who] = (current, negative)
    assert len(seen) == 2 * (row["depth"] + 1)
    assert {neg for _, neg in terminal.values()} == {False, True}
    assert goal in {goal for goal, _ in terminal.values()}
    actual_goal, negative = terminal[person]
    answer = ("false" if negative else "true") if goal == actual_goal else "unknown"
    assert row["answer"] == answer
    return prompt[:start], prompt[row["statement_ends"][1]:start], roots, terminal, person, goal


def verify(data):
    manifest = json.loads((data / "MANIFEST.json").read_bytes())
    assert manifest["eval_only"]
    for name, pin in manifest["files"].items():
        assert hashlib.sha256((data / name).read_bytes()).hexdigest() == pin["sha256"]
        assert len(load(data, name.removesuffix(".jsonl.gz"))) == pin["rows"]
    groups, worlds, matched, seen_prompts = defaultdict(list), set(), {}, set()
    for lang in ("en", "uk"):
        rows = load(data, f"held_{lang}")
        assert load(data, f"held_{lang}-input") == [{k: r[k] for k in ("id", "prompt")} for r in rows]
        for row in rows:
            coordinates = tuple(row[field] for field in ("swapped", "person_index", "goal_index"))
            assert row["id"] == f"{row['world_id']}/{lang}/" + "/".join(map(str, coordinates))
            assert row["prompt"] not in seen_prompts
            seen_prompts.add(row["prompt"])
            formal = row["formal"]
            key = (row["world_id"], coordinates)
            assert matched.setdefault(key, formal) == formal
            groups[row["world_id"], lang].append((row, check(row)))
            worlds.add(row["world_id"])
    totals = Counter()
    depths = Counter()
    for (_, lang), group in groups.items():
        assert len(group) == 8
        coords = [(row["swapped"], row["person_index"], row["goal_index"]) for row, _ in group]
        assert set(coords) == {(s, p, g) for s in (0, 1) for p in (0, 1) for g in (0, 1)}
        assert Counter(row["answer"] for row, _ in group) == {"true": 2, "false": 2, "unknown": 4}
        a, b = ([value for row, value in group if row["swapped"] == s] for s in (0, 1))
        assert len(set(value[0] for value in a)) == len(set(value[0] for value in b)) == 1
        assert a[0][1] == b[0][1]
        ar, br = a[0][2], b[0][2]
        p0, p1 = ar.keys()
        assert br == {p0: ar[p1], p1: ar[p0]}
        assert a[0][3] == {p0: b[0][3][p1], p1: b[0][3][p0]}
        goals = tuple(goal for goal, _ in a[0][3].values())
        depth = group[0][0]["depth"]
        depths[lang, depth] += 1
        for row, parsed in group:
            assert row["depth"] == depth
            assert parsed[4:] == ((p0, p1)[row["person_index"]], goals[row["goal_index"]])
        for original, crossed in zip(a, b, strict=True):
            # Names can only occur in the two facts; the rest is byte-identical.
            facts = original[0][:-len(original[1])]
            token = rb"\b(?:" + p0.encode() + rb"|" + p1.encode() + rb")\b"
            swapped_facts = re.sub(token, lambda m: p1.encode() if m[0] == p0.encode() else p0.encode(), facts)
            assert crossed[0] == swapped_facts + original[1]
        for drop, label in enumerate(("ignore_root_swap", "ignore_person", "ignore_goal")):
            buckets = defaultdict(Counter)
            for coord, (row, _) in zip(coords, group, strict=True):
                buckets[coord[:drop] + coord[drop + 1:]][row["answer"]] += 1
            best = sum(max(counts.values()) for counts in buckets.values())
            assert best == 4
            totals[lang, label, "rows"] += best
            totals[lang, label, "complete"] += best == 8
    assert len(worlds) == 96 and len(groups) == 192 and len(seen_prompts) == 1536
    assert depths == {(lang, depth): 24 for lang in ("en", "uk") for depth in range(2, 6)}
    return {"worlds": len(worlds), "groups": len(groups), "rows": len(seen_prompts),
            "shortcuts": {"/".join(k): n for k, n in sorted(totals.items())}}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), indent=2, sort_keys=True))
