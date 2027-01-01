"""Independently solve the actual training wire and audit pinned held overlap."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path
import re
import subprocess

DATED = "reasoning-dated-arithmetic-20261229"
HELD = "reasoning-dated-capacity-held-20270101"
PINS = {
    "5b461593d8ccb38d6c0191e8a4e670642804f449": [
        f"{DATED}/data/train.jsonl.gz", f"{DATED}/data/held-input.jsonl.gz"],
    "9044aae86563628df22fe3d43119e9c2caa41a0e": [
        f"{DATED}/stage-c-replay-expanded-v1/data/train.jsonl.gz"],
    "3832a33cdd6a9228c7971e1d6fa2b638d0048c97": [
        f"{DATED}/stage-c-held-restoration-v1/{name}.jsonl.gz" for name in ("prompts", "history")],
    "bc84013700c82873f2aef7b8ee815d44ef059a76": [
        f"{DATED}/stage-c-held-restoration-48-v1/shard-{i:02d}/{name}.jsonl.gz"
        for i in range(1, 7) for name in ("prompts", "history")],
    "5b55bc3f768bc99cbbccc3d064d96762bd3a86f7": [
        f"{HELD}/data/quality/{name}.jsonl.gz" for name in ("prompts", "correct", "stale", "swapped")],
}
WIRE = re.compile(r"(Gallery|Greenhouse|Studio|Library) (TR\d{5}[-a-z0-9]*) records "
                  r"(\d+) (charts|seedlings|clips|headsets)\. Status: (dated|undated)\.")
CLOCK = {
    "en": re.compile(r"Log cutoff: day (\d+)\. Service day: (\d+)\."),
    "uk": re.compile(r"Зріз журналу: день (\d+)\. Потрібний день: (\d+)\."),
}
QUESTIONS = {
    "en": [
        ("museum", r"How many more charts does Gallery (TR\d+) hold than Gallery (TR\d+)\?"),
        ("greenhouse", r"Add the seedlings in Greenhouse (TR\d+) and Greenhouse (TR\d+)\. What is the total\?"),
        ("captions", r"What is the number of captioned clips reported by Studio (TR\d+)\?"),
        ("listening", r"How many headsets does Library (TR\d+) list\?"),
    ],
    "uk": [
        ("museum", r"На скільки більше схем у галереї (TR\d+), ніж у галереї (TR\d+)\?"),
        ("greenhouse", r"Скільки саджанців загалом у теплицях (TR\d+) і (TR\d+)\?"),
        ("captions", r"Скільки роликів із субтитрами зазначила студія (TR\d+)\?"),
        ("listening", r"Скільки навушників зазначила бібліотека (TR\d+)\?"),
    ],
}
FIELDS = dict(museum=("Gallery", "charts"), greenhouse=("Greenhouse", "seedlings"),
              captions=("Studio", "clips"), listening=("Library", "headsets"))


def digest(blob):
    return sha256(blob).hexdigest()


def unpack(blob):
    return [json.loads(line) for line in gzip.decompress(blob).splitlines()]


def normalized(text):
    return " ".join(text.casefold().split())


def skeleton(text):
    return re.sub(r"\b[a-z]+\d+\b|\d+", "0", normalized(text))


def snapshot(history):
    # Search latest observed event per support without relying on input order.
    result = []
    for support in sorted({e["support"] for e in history["events"]}):
        candidates = [e for e in history["events"] if e["support"] == support
                      and e["episode"] <= history["observed_at"]]
        if not candidates:
            continue
        event = max(candidates, key=lambda entry: entry["episode"])
        if event["op"] == "put" and event["from"] <= history["valid_at"] < event["until"]:
            result.append((support, event["episode"], event["from"], event["until"], event["text"]))
    return tuple(result)


def solve(family, codes, assertions):
    if any(code not in assertions for code in codes):
        return "UNKNOWN"
    selected = [assertions[code] for code in codes]
    place, units = FIELDS[family]
    assert all(entry[0] == place and entry[3] == units for entry in selected)
    target = int(selected[0][2])
    if family == "museum":
        return str(target - int(selected[1][2]))
    if family == "greenhouse":
        return str(target + int(selected[1][2]))
    if family == "listening" and selected[0][4] == "undated":
        return f"UNDATED {target}"
    return str(target)


def screen(repo):
    prior = defaultdict(set)
    pins = []
    for rev, paths in PINS.items():
        for path in paths:
            blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{rev}:{path}"])
            rows = unpack(blob)
            pins.append(dict(commit=rev, path=path, sha256=digest(blob), rows=len(rows)))
            for row in rows:
                prior["id"].add(row["id"])
                if row.get("group_id"):
                    prior["group"].add(row["group_id"])
                if "prompt" in row:
                    prior["prompt"].add(normalized(row["prompt"]))
                    prior["wording"].add(skeleton(row["prompt"]))
                if row.get("history"):
                    prior["history"].add(json.dumps(row["history"], sort_keys=True))
                    prior["snapshot"].add(snapshot(row["history"]))
    return prior, pins


def verify(repo, data):
    manifest = json.loads((data / "MANIFEST.json").read_text())
    prior, pins = screen(repo)
    files = {}
    for name, expected in manifest["files"].items():
        blob = (data / name).read_bytes()
        files[name] = unpack(blob)
        assert expected == {"rows": len(files[name]), "sha256": digest(blob)}
    rows, index = files["train.jsonl.gz"], files["index.jsonl.gz"]
    assert len(rows) == len(index) == 480 and len({row["id"] for row in rows}) == 480
    worlds, groups = defaultdict(list), defaultdict(list)
    balance, answers = Counter(), Counter()
    for row, meta in zip(rows, index, strict=True):
        assert all(row[k] == meta[k] for k in ("id", "group_id", "language"))
        assert set(row) == {"id", "group_id", "topic", "language", "prompt", "response", "history"}
        assert row["topic"] == "dated_capacity"
        history, lang, prompt = row["history"], row["language"], row["prompt"]
        cutoff = CLOCK[lang].search(prompt)
        assert cutoff and tuple(map(int, cutoff.groups())) == (history["observed_at"], history["valid_at"])
        results = [(family, match.groups()) for family, regex in QUESTIONS[lang] if (match := re.search(regex, prompt))]
        assert len(results) == 1 and results[0][0] == meta["family"]
        family, codes = results[0]
        visible = snapshot(history)
        assert len(visible) == meta["visible_nodes"]
        assertions = {}
        for *_, text in visible:
            match = WIRE.fullmatch(text)
            assert match and match[2] not in assertions
            assertions[match[2]] = match.groups()
        expected = solve(family, codes, assertions)
        assert row["response"] == expected
        target_text = WIRE.fullmatch(visible[meta["query_slot"]][-1])
        assert target_text and target_text[2] == codes[0] + ("-reserve" if expected == "UNKNOWN" else "")
        assert not any(code.endswith("-expired") for code in assertions)
        if family in ("museum", "greenhouse") and expected != "UNKNOWN":
            # Both requested facts are necessary to this arithmetic response.
            for code in codes:
                assert solve(family, codes, {k: v for k, v in assertions.items() if k != code}) == "UNKNOWN"
        forbidden = (("id", row["id"]), ("group", row["group_id"]), ("prompt", normalized(prompt)),
                     ("wording", skeleton(prompt)), ("history", json.dumps(history, sort_keys=True)),
                     ("snapshot", visible))
        assert all(value not in prior[kind] for kind, value in forbidden)
        worlds[meta["world_id"]].append(row)
        groups[row["group_id"], lang].append(row)
        balance[meta["visible_nodes"], meta["position"], meta["scope"], lang] += 1
        answers["unknown" if expected == "UNKNOWN" else "undated" if expected.startswith("UNDATED ") else "numeric"] += 1
    assert len(worlds) == 240 and len(groups) == 240
    for twins in worlds.values():
        a, b = twins
        assert {a["language"], b["language"]} == {"en", "uk"}
        assert a["history"] == b["history"] and a["response"] == b["response"]
    for twins in groups.values():
        a, b = twins
        assert a["prompt"] == b["prompt"] and a["response"] != b["response"] and a["history"] != b["history"]
    assert len({row["prompt"] for row in rows}) == 240
    assert len({json.dumps(twins[0]["history"], sort_keys=True) for twins in worlds.values()}) == 240
    widths = (8, 16, 32, 48, 64)
    scopes = ("revised", "withdrawn", "retrospective", "unobserved", "effective", "expired",
              "dated_after_undated", "undated")
    cells = set(product(widths, ("early", "middle", "late"), scopes, ("en", "uk")))
    assert set(balance) == cells and set(balance.values()) == {2}
    assert answers == {"numeric": 240, "unknown": 180, "undated": 60}
    return {"rows": len(rows), "worlds": len(worlds), "different_gold_prompt_twins": len(groups),
            "balanced_cells": len(balance), "rows_per_width": {width: 96 for width in widths},
            "labels": dict(answers), "screened_blobs": pins,
            "checked_collisions": {key: 0 for key in ("id", "group", "prompt", "wording", "history", "snapshot")}}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--data", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(verify(args.repo, args.data), indent=2, sort_keys=True))
