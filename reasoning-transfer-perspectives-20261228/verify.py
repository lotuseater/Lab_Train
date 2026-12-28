"""Reconstruct release ledgers from text and audit grouping, answers and shortcuts."""

import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import accumulate, permutations, product
import json
from pathlib import Path
import re

from score import parse, read


CODE = r"[A-Z][0-9]"
EVENT = {
    "en/train": (rf"(\d+)\. ({CODE}) sent (\d+) to ({CODE})\.", False),
    "en/held": (rf"(\d+)\. Delivery to ({CODE}): (\d+) from ({CODE})\.", True),
    "uk/train": (rf"(\d+)\. З пункту ({CODE}) передали (\d+) до пункту ({CODE})\.", False),
    "uk/held": (rf"(\d+)\. До пункту ({CODE}) надійшло (\d+) з пункту ({CODE})\.", True),
}
QUESTION = {
    "en": rf"For ({CODE}), what was the change at transfer (\d+) and the stock after the last transfer\?",
    "uk": rf"Для пункту ({CODE}) знайдіть зміну під час передачі №(\d+) та залишок після останньої передачі\.",
}


def reconstruct(prompt, split, language):
    heading, *records, question, schema = prompt.splitlines()
    starts = {code: int(q) for code, q in re.findall(rf"({CODE}) = (\d+)", heading)}
    actor, focal = re.fullmatch(QUESTION[language], question).groups()
    assert len(starts) == 4 and actor in starts and schema
    pattern, receiver_first = EVENT[f"{language}/{split}"]
    events = []
    for i, row in enumerate(records, 1):
        position, a, n, b = re.fullmatch(pattern, row).groups()
        assert int(position) == i and a in starts and b in starts and a != b and int(n) > 0
        events.append((b, a, int(n)) if receiver_first else (a, b, int(n)))
    focal = int(focal) - 1
    assert 0 <= focal < len(events)
    return starts, tuple(events), actor, focal


def contributions(actor, events):
    return [n * ((actor == b) - (actor == a)) for a, b, n in events]


def prefix_balances(starts, events):
    return {actor: tuple(accumulate(contributions(actor, events), initial=start))
            for actor, start in starts.items()}


def prefix_legal(starts, events):
    return all(min(history) >= 0 for history in prefix_balances(starts, events).values())


def flip(event):
    a, b, n = event
    return b, a, n


def signature(starts, events):
    return min((tuple(starts[code] for code in order),
                tuple((min(order.index(a), order.index(b)), max(order.index(a), order.index(b)), n)
                      for a, b, n in events))
               for order in permutations(starts))


def verify(data):
    manifest = json.loads((data / "MANIFEST.json").read_text())
    for filename, record in manifest["files"].items():
        assert hashlib.sha256((data / filename).read_bytes()).hexdigest() == record["sha256"]
        assert sum(1 for _ in read(data / filename)) == record["rows"]
    exported = set()
    shapes = set()
    audit = {}
    for name in ("train", "held", "held-control"):
        is_train = name == "train"
        input_rows = list(read(data / f"{name}{'' if is_train else '-input'}.jsonl.gz"))
        keys = {} if is_train else {row["id"]: row for row in read(data / f"{name}-key.jsonl.gz")}
        assert is_train or len(keys) == len(input_rows)
        stats = defaultdict(Counter)
        groups = defaultdict(dict)
        bags = defaultdict(set)
        ids_by_group = defaultdict(list)
        held_edit_positions = defaultdict(set)
        for row in input_rows:
            packed = row["id"]
            group, language, digits = packed.rsplit("-", 2)
            cell = tuple(map(int, digits))
            scope = "train" if is_train else "held"
            assert set(row) == ({"id", "prompt", "response", "group_id", "language", "domain"} if is_train else {"id", "prompt"})
            assert row["prompt"] not in exported
            exported.add(row["prompt"])
            starts, events, actor, focal = reconstruct(row["prompt"], scope, language)
            balances = prefix_balances(starts, events)
            assert all(min(prefix) >= 0 for prefix in balances.values())
            assert len({sum(t) for t in zip(*balances.values(), strict=True)}) == 1
            delta = contributions(actor, events)[focal]
            assert delta != 0
            total = balances[actor][-1]
            if is_train:
                assert parse(row["response"]) == (actor, delta, total)
                assert row["group_id"] == group and row["language"] == language
                assert row["domain"] in manifest["sampling_audit"]["train"]["families"]
            else:
                key = keys.pop(packed)
                assert (key["actor"], key["delta"], key["total"]) == (actor, delta, total)
                assert (key["group_id"], key["language"], key["cell"]) == (group, language, list(cell))
                assert key["family"] in manifest["sampling_audit"]["held"]["families"]
                assert (key["events"], key["focal"]) == (len(events), focal + 1)
                assert key["control"] == (None if group.split("-")[1] == "paired" else group.split("-")[1])
                held_edit_positions[group].add(key["distractor"] - 1)
            category = "paired" if is_train else key["control"] or "paired"
            for bucket in (f"{category}/all", f"{category}/{language}", f"{category}/{language}/{len(events)}"):
                stats[bucket].update({
                    "rows": 1, "always_gain_joint": delta > 0,
                    "always_focal_sender_joint": actor == events[focal][0],
                    "opening_plus_focal_joint": starts[actor] + delta == total,
                    "positive_change": delta > 0, "zero_final": total == 0,
                })
            assert (language, cell) not in groups[group]
            bags[group, language, cell[-1]].add(tuple(sorted(re.findall(r'\w+|[^\w\s]', row["prompt"]))))
            groups[group][language, cell] = starts, events, actor, focal, delta, total
            ids_by_group[group].append(packed)
        assert all(len(word_bags) == 1 for word_bags in bags.values())
        for group, variants in groups.items():
            kind = group.split("-")[1]
            assert is_train or name == ("held" if kind == "paired" else "held-control")
            cells = tuple(product(range(2), repeat=3)) if kind == "paired" else ((0, 0, 0), (0, 0, 1))
            assert set(variants) == set(product(("en", "uk"), cells))
            for cell in cells:
                assert variants["en", cell] == variants["uk", cell]
            starts, original, a, focal, _, _ = variants["en", (0, 0, 0)]
            b = variants["en", (0, 0, 1)][2]
            assert {a, b} == set(original[focal][:2])
            shape = signature(starts, original)
            assert shape not in shapes
            shapes.add(shape)
            if kind == "zero_eligible":
                assert all(not prefix_legal(starts, original[:i] + (flip(event),) + original[i+1:])
                           for i, event in enumerate(original))
            distractors = [i for i, event in enumerate(original) if set(event[:2]).isdisjoint((a, b))]
            if kind == "untouched":
                assert any(all(prefix_legal(starts, tuple(flip(event) if j in edits else event
                                                        for j, event in enumerate(original)))
                               for edits in ((focal,), (i,), (focal, i))) for i in distractors)
            if kind == "paired":
                changed = variants["en", (0, 1, 0)][1]
                difference = [i for i, (x, y) in enumerate(zip(original, changed, strict=True)) if x != y]
                assert len(difference) == 1 and difference[0] in distractors
                distractor = difference[0]
                if not is_train:
                    assert held_edit_positions[group] == {distractor}
                for cell in cells:
                    f, d, owner = cell
                    opening, history, who, position, delta, total = variants["en", cell]
                    assert opening == starts and position == focal and who == (a, b)[owner]
                    flipped = ((focal,) if f else ()) + ((distractor,) if d else ())
                    assert history == tuple(flip(e) if i in flipped else e for i, e in enumerate(original))
                    assert variants["en", (f, 0, owner)][4:] == (delta, total)
                    assert variants["en", (1 - f, d, owner)][5] != total
                    assert variants["en", (f, d, 1 - owner)][4] == -delta
            stats[f"{kind}/worlds"].update({
                "worlds": 1,
                "opening_plus_focal_complete": all(opening[who] + delta == total
                                                  for opening, _, who, _, delta, total in variants.values()),
                "always_gain_complete": 0,
                "always_focal_sender_complete": 0,
            })
        if is_train:
            batches = list(read(data / "train-groups.jsonl.gz"))
            assert len(batches) == len(groups)
            assert {batch["group_id"]: batch["rows"] for batch in batches} == dict(ids_by_group)
            assert all(len(batch["rows"]) == 16 for batch in batches)
        audit[name] = stats
    audit["unique_shape_count"] = len(shapes)
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).parent / "data")
    args = parser.parse_args()
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))
