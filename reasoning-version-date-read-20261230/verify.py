"""Parse visible evidence independently, audit pairing and score exact predictions."""
from collections import Counter, defaultdict
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3

SITE = r"[A-Za-z]+-\d+"
YEAR = r"\d{4}"
FIELDS_EN = r"reading-room seats|event slots"
FIELDS_UK = r"місця в читальній залі|місця для подій"
EVIDENCE = {
    "en": re.compile(rf"(?P<year>{YEAR}): branch (?P<site>{SITE}) recorded (?P<value>\d+) (?P<field>{FIELDS_EN})\."),
    "uk": re.compile(rf"(?P<year>{YEAR}): філія (?P<site>{SITE}), (?P<field>{FIELDS_UK}) — (?P<value>\d+)\."),
}
QUESTIONS = {
    "en": re.compile(rf"At the end of (?P<year>{YEAR}), how many (?P<field>{FIELDS_EN}) applied at branch (?P<site>{SITE})\?"),
    "uk": re.compile(rf"Філія (?P<site>{SITE}): скільки було на кінець (?P<year>{YEAR}) року\? Показник — (?P<field>{FIELDS_UK})\."),
}
FIELDS = {field: slot for labels in (FIELDS_EN, FIELDS_UK)
          for slot, field in enumerate(labels.split("|"))}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_file(root, manifest, name):
    compressed = (root / name).read_bytes()
    pin = manifest["files"][name]
    require(hashlib.sha256(compressed).hexdigest() == pin["sha256"], f"SHA-256 mismatch: {name}")
    rows = list(map(json.loads, gzip.decompress(compressed).splitlines()))
    require(len(rows) == pin["rows"], f"row count mismatch: {name}")
    require(len({row["id"] for row in rows}) == len(rows), f"duplicate ID: {name}")
    return rows


def inputs(root):
    manifest = json.loads((root / "MANIFEST.json").read_bytes())
    return (checked_file(root, manifest, "held-input.jsonl.gz"),
            checked_file(root, manifest, "held-key.jsonl.gz"))


def parse(prompt, lang):
    evidence = [EVIDENCE[lang].fullmatch(line) for line in prompt["context"].splitlines()[1:]]
    query = QUESTIONS[lang].fullmatch(prompt["question"].splitlines()[0])
    require(all(evidence) and query, f"cannot parse visible row {prompt['id']}")
    facts = [(m["site"], FIELDS[m["field"]], int(m["year"]), int(m["value"])) for m in evidence]
    return facts, (query["site"], FIELDS[query["field"]], int(query["year"]))


def oracle_and_controls(db, facts, query):
    db.execute("DELETE FROM facts")
    db.executemany("INSERT INTO facts VALUES (?, ?, ?, ?)", facts)

    def latest(where, args, order="year DESC, value DESC"):
        value = db.execute(
            f"SELECT value, year FROM facts WHERE {where} ORDER BY {order} LIMIT 1", args
        ).fetchone()
        return value if value else (None, None)

    site, field, cutoff = query
    return {
        "sql": latest("site = ? AND field = ? AND year <= ?", query),
        "ignore_cutoff": latest("site = ? AND field = ?", (site, field)),
        "ignore_site": latest("field = ? AND year <= ?", (field, cutoff)),
        "ignore_field": latest("site = ? AND year <= ?", (site, cutoff)),
        "last_eligible_mention": latest("site = ? AND field = ? AND year <= ?", query, "rowid DESC"),
        "always_none": (None, None),
    }


def summarize(keys, predictions):
    groups = defaultdict(list)
    for key, answer in zip(keys, predictions, strict=True):
        groups["all"].append((key, answer))
        groups[key["lang"]].append((key, answer))
        groups[f"cut/{key['cut']}"].append((key, answer))
        groups[f"offset/{key['offset']}"].append((key, answer))
        groups[f"versions/{key['versions']}"].append((key, answer))
    result = {}
    for name, rows in groups.items():
        outcomes = defaultdict(list)
        pairs = defaultdict(list)
        cut_sweeps = defaultdict(list)
        for key, answer in rows:
            correct = answer == (key["value"], key["year"])
            outcomes[key["world"]].append(correct)
            pairs[key["world"], key["lang"], key["order"], key["cut"]].append(correct)
            cut_sweeps[key["world"], key["lang"], key["order"], key["offset"]].append(correct)
        result[name] = {
            "exact": sum(sum(v) for v in outcomes.values()), "rows": len(rows),
            "strict_world": sum(all(v) for v in outcomes.values()), "worlds": len(outcomes),
        }
        if all(len(sweep) == 4 for sweep in cut_sweeps.values()):
            result[name]["all_cutoffs_exact"] = sum(all(sweep) for sweep in cut_sweeps.values())
            result[name]["cutoff_sweeps"] = len(cut_sweeps)
        if all(len(pair) == 2 for pair in pairs.values()):
            result[name]["both_shift_exact"] = sum(all(pair) for pair in pairs.values())
            result[name]["shift_pairs"] = len(pairs)
    return result


def verify(prompts, keys):
    require(len(prompts) == len(keys) == 2048, "unexpected held size")
    require(len({(p["context"], p["question"]) for p in prompts}) == 2048, "duplicate prompt")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE facts(site TEXT, field INTEGER, year INTEGER, value INTEGER)")
    controls = defaultdict(list)
    world_facts, by_world, normalized_queries = {}, defaultdict(list), {}
    cells = Counter()
    for prompt, key in zip(prompts, keys, strict=True):
        identity = (key["world"], key["lang"], key["order"], str(key["offset"]), key["cut"])
        require(prompt["id"] == key["id"] == "/".join(identity), "ID misaligned")
        facts, query = parse(prompt, key["lang"])
        site, field, cutoff = query
        exact_key = [x for x in facts if x[:2] == (site, field)]
        require(len(exact_key) == key["versions"] and len(facts) == 3 * key["versions"] + 1, "wrong support")
        require({x[:2] for x in facts if x[2] <= cutoff} >= {
            (site, 1 - field), next(x[:2] for x in facts if x[0] != site and x[1] == field),
        }, "missing eligible look-alike")
        offset = key["offset"]
        normalized = [(s, f, y - offset, v) for s, f, y, v in facts]
        canonical = normalized if key["order"] == "shuffled" else normalized[::-1]
        common_query = (key["world"], key["cut"])
        require(normalized_queries.setdefault(common_query, cutoff - offset) == cutoff - offset,
                "paired cutoff moved independently of evidence")
        common = (canonical, site, field)
        require(world_facts.setdefault(key["world"], common) == common, "pair changed semantic evidence")
        by_world[key["world"]].append(key)
        cells[key["lang"], key["order"], offset, key["cut"], key["versions"]] += 1
        scores = oracle_and_controls(db, facts, query)
        require(scores.pop("sql") == (key["value"], key["year"]), f"oracle mismatch {key['id']}")
        require((key["year"] is None) == (key["cut"] == "none"), "wrong null cell")
        if key["cut"] == "between":
            require(key["year"] < cutoff < max(r[2] for r in exact_key), "not strictly between dates")
        if key["cut"] in ("boundary", "latest"):
            require(key["year"] == cutoff, "not on inclusive boundary")
        for label, answer in scores.items():
            controls[label].append(answer)
    require(len(by_world) == 64 and all(len(rows) == 32 for rows in by_world.values()),
            "wrong world grouping")
    require(len(cells) == 64 and set(cells.values()) == {32}, "held cells not balanced")
    return {name: summarize(keys, values) for name, values in controls.items()}


def predictions(path, keys):
    """Read one full answer per ID; wrong formatting and missing answers count as wrong."""
    expected = {row["id"] for row in keys}
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        identity, answer = row["id"], row["answer"].strip()
        require(identity in expected and identity not in found, f"unknown or duplicate result {identity}")
        match = re.fullmatch(r"([1-9]\d*)[ \t]+(\d{4})", answer)
        found[identity] = ((None, None) if answer == "NONE"
                           else tuple(map(int, match.groups())) if match else None)
    report = summarize(keys, [found.get(row["id"]) for row in keys])
    report["present_rows"] = len(found)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "data")
    cli.add_argument("--predictions", type=Path)
    args = cli.parse_args()
    prompts, keys = inputs(args.data)
    report = verify(prompts, keys)
    if args.predictions:
        report = predictions(args.predictions, keys)
    print(json.dumps(report, indent=2, sort_keys=True))
