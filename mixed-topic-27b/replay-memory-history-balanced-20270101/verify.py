"""Independently parse and solve every history pair and inspect replay lineage."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import unicodedata


EVENTS = {
    "en": (
        ("write", r"Set the number of items in ([A-Z]{2}) to (\d+)\."),
        ("increment", r"Add (\d+) items to ([A-Z]{2})\."),
        ("multiply", r"Multiply the count in ([A-Z]{2}) by (\d+)\."),
        ("transfer", r"Move (\d+) items from ([A-Z]{2}) to ([A-Z]{2})\."),
        ("swap", r"Exchange all the contents of ([A-Z]{2}) and ([A-Z]{2})\."),
    ),
    "uk": (
        ("write", r"Встановіть кількість предметів у контейнері ([A-Z]{2}) на позначці (\d+)\."),
        ("increment", r"Додайте (\d+) предметів до контейнера ([A-Z]{2})\."),
        ("multiply", r"Помножте кількість предметів у контейнері ([A-Z]{2}) на (\d+)\."),
        ("transfer", r"Перекладіть (\d+) предметів із контейнера ([A-Z]{2}) до контейнера ([A-Z]{2})\."),
        ("swap", r"Поміняйте місцями весь вміст контейнерів ([A-Z]{2}) і ([A-Z]{2})\."),
    ),
}
ANSWER = {
    "en": r"([A-Z]{2}) contains (\d+) items and ([A-Z]{2}) contains (\d+) items\.",
    "uk": r"У контейнері ([A-Z]{2}) — (\d+), у контейнері ([A-Z]{2}) — (\d+)\.",
}


def require(condition, cause):
    if not condition:
        raise ValueError(cause)


def read_bytes(path):
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == ".gz" else data


def read(path):
    return list(map(json.loads, read_bytes(path).splitlines()))


def key(row):
    return " ".join(unicodedata.normalize("NFC", row["prompt"]).casefold().split())


def ids(row):
    return {row[k] for k in ("id", "group_id", "world_id") if row.get(k)}


def decode(line, lang):
    for op, pattern in EVENTS[lang]:
        match = re.fullmatch(pattern, line)
        if match:
            return op, match.groups()
    raise ValueError(f"unparsed event {line!r}")


def trace_back(container, events):
    # Express the queried final total as an affine function of one earlier
    # container. Walking backwards also follows the source of an exchange.
    scale, offset = 1, 0
    for op, args in reversed(events):
        if op == "write" and args[0] == container:
            return scale * int(args[1]) + offset
        if op == "increment" and args[1] == container:
            offset += scale * int(args[0])
        if op == "multiply" and args[0] == container:
            scale *= int(args[1])
        if op == "transfer":
            n, sender, receiver = args
            offset += scale * int(n) * ((container == receiver) - (container == sender))
        if op == "swap" and container in args:
            left, right = args
            container = right if container == left else left
    raise ValueError(f"no initial value for {container}")


def main(args):
    corpus = read(args.train)
    source = {row["id"]: row for row in read(args.source)}
    held = [row for path in args.held for row in read(path)]
    protected_ids = set().union(*(ids(row) for row in held), *(ids(row) for row in read(args.exclusions)))
    protected_prompts = {key(row) for row in held if row.get("prompt")}
    require(len(corpus) == len({r["id"] for r in corpus}) == len({key(r) for r in corpus}) == 3200,
            "row, ID or prompt count")
    pair_map = defaultdict(list)
    ordinary_groups = set()
    for row in corpus:
        require(not ids(row) & protected_ids and key(row) not in protected_prompts, "held/exclusion overlap")
        if not row["topic"].startswith("memory-history-"):
            require(source.get(row["id"]) == row, "ordinary row lineage")
            require(row["group_id"] not in ordinary_groups, "duplicated ordinary group")
            ordinary_groups.add(row["group_id"])
            continue
        header, *event_text, query = row["prompt"].splitlines()
        require(len(event_text) == 7, "wrong event count")
        lang = row["language"]
        x, a, y, b = re.fullmatch(ANSWER[lang], row["response"]).groups()
        require(re.findall(r"\b[A-Z]{2}\b", query) == [x, y], "answer associates the wrong containers")
        events = [decode(event, lang) for event in event_text]
        require((trace_back(x, events), trace_back(y, events)) == (int(a), int(b)), "wrong answer")
        pair_map[row["group_id"]].append((header, query, event_text, (a, b)))
    for group, pair in pair_map.items():
        require(len(pair) == 2, f"incomplete pair {group}")
        (h1, q1, events1, a1), (h2, q2, events2, a2) = pair
        require((h1, q1) == (h2, q2) and events1[:3] == events2[:3] and events1[4::2] == events2[4::2]
                and (events1[3], events1[5]) == (events2[5], events2[3]) and a1 != a2, f"invalid pair {group}")
    require(len(pair_map) == 400 and len(ordinary_groups) == 2400 and not ordinary_groups & pair_map.keys(),
            "effective groups")
    strata = Counter(f"{r['language']}/{r['topic']}" for r in corpus)
    require(Counter(strata.values()) == {100: 8, 200: 12}, "stratum counts")
    print(json.dumps({"rows": 3200, "train_jsonl_sha256": hashlib.sha256(read_bytes(args.train)).hexdigest(),
                      "history_pairs": len(pair_map), "independent_history_answers": 2 * len(pair_map),
                      "order_invariant_pair_complete_at_most": 0,
                      "order_invariant_row_accuracy_at_most": 0.5,
                      "ordinary_groups": len(ordinary_groups), "checked_held_rows": len(held),
                      "exact_held_or_exclusion_overlap": 0, "strata": strata}, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "source", "exclusions"):
        parser.add_argument(name, type=Path)
    parser.add_argument("held", nargs="+", type=Path)
    main(parser.parse_args())
