"""Reparse both visible surfaces and validate labels independently."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re

from build import LENGTHS, formal_signature

NAME = r"([A-Za-z]+)"
NUM = r"(\d+)"
PATTERNS = {
    ("dev", "en"): (
        rf"{NAME} opens with {NUM} tiles", rf"Add {NUM} to {NAME}",
        rf"Remove {NUM} from {NAME}", rf"Move {NUM} from {NAME} to {NAME}",
        rf"How many tiles does {NAME} have at closing",
    ),
    ("held", "en"): (
        rf"Initial stock for {NAME}: {NUM} tiles", rf"{NAME} receives a new batch of {NUM}",
        rf"{NAME} sends {NUM} out of the store", rf"{NAME} passes {NUM} to {NAME}",
        rf"What is the final tile count for {NAME}",
    ),
    ("dev", "uk"): (
        rf"На початку запас {NAME} становить {NUM} одиниць плитки", rf"Додайте {NUM} до запасу {NAME}",
        rf"Відніміть {NUM} від запасу {NAME}", rf"Передайте {NUM} із запасу {NAME} до запасу {NAME}",
        rf"Скільки одиниць плитки має {NAME} наприкінці",
    ),
    ("held", "uk"): (
        rf"Початковий запас {NAME}: {NUM} одиниць плитки", rf"{NAME} отримує нову партію з {NUM} одиниць",
        rf"{NAME} відправляє {NUM} одиниць за межі складу", rf"{NAME} передає {NUM} одиниць до запасу {NAME}",
        rf"Який підсумковий запас плитки у {NAME}",
    ),
}


def parse(row):
    lang = row["wording"]["language"]
    parser = PATTERNS[row["split"], lang]
    prompt = row["prompt"].encode()
    statements = []
    marks = [0, *row["statement_ends"]]
    assert marks == sorted(set(marks))
    for a, b in zip(marks, marks[1:]):
        sentence = prompt[a:b].decode().strip()
        (i, match), = [(i, m) for i, pattern in enumerate(parser[:4])
                       if (m := re.fullmatch(pattern + r"\.", sentence))]
        names = [g for g in match.groups() if g.isalpha()]
        n, = [int(g) for g in match.groups() if g.isdecimal()]
        data = {"who": names[0], "n": n}
        if i == 0:
            data["items"] = "tiles"
        if i == 3:
            data["other"] = names[1]
        statements.append([("c_start", "c_find", "c_lose", "c_give")[i], data])
    question = prompt[marks[-1]:row["question_end"]].decode().strip()
    target = re.fullmatch(parser[4] + r"\?", question)[1]
    assert prompt[row["question_end"]:].decode() == ("\nAnswer:" if lang == "en" else "\nВідповідь:")
    assert statements == row["statements"] and row["question"] == ["q_count", {"who": target, "items": "tiles"}]
    values = Counter()
    effect = []
    for op, args in statements:
        name, n = args["who"], args["n"]
        d = Counter()
        if op in ("c_start", "c_find"):
            d[name] += n
        else:
            d[name] -= n
            if op == "c_give":
                d[args["other"]] += n
        values.update(d)
        assert all(v >= 0 for v in values.values())
        collapse = d[target]
        effect.append(collapse)
    value = sum(effect)
    assert value == values[target] == int(row["answer"])
    assert effect[0] + effect[1] != value and sum(effect[:10]) != value
    assert len(statements) == row["statement_count"] and len(statements) - 2 == row["essential_updates"]
    assert all(effect[2:]), "update does not affect target"
    return formal_signature(statements, target)


def load(data, name):
    return list(map(json.loads, gzip.decompress((data / f"{name}.jsonl.gz").read_bytes()).splitlines()))


def verify(root):
    manifest = json.loads((root / "MANIFEST.json").read_bytes())
    for name, pin in manifest["files"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == pin["sha256"]
        assert len(load(root, name.removesuffix(".jsonl.gz"))) == pin["rows"]
    prior, prior_worlds, prompts, result = set(), set(), set(), {}
    for split, multiplicity in (("dev", 1), ("held", 3)):
        en, uk = load(root, split), load(root, split + "_uk")
        assert len(en) == len(uk) == len(LENGTHS) * 41 * multiplicity
        for stem, rows in ((split, en), (split + "_uk", uk)):
            assert load(root, stem + "-input") == [{k: r[k] for k in ("id", "prompt")} for r in rows]
        shapes, worlds = set(), set()
        cells = Counter()
        for a, b in zip(en, uk, strict=True):
            assert a["world_id"] == b["world_id"] and a["id"] != b["id"]
            assert a["formal"] == b["formal"] and a["answer"] == b["answer"]
            fingerprint = parse(a)
            assert fingerprint == parse(b)
            assert fingerprint not in prior | shapes
            shapes.add(fingerprint)
            world = a["world_id"]
            assert world not in prior_worlds | worlds
            worlds.add(world)
            for prompt in (a["prompt"], b["prompt"]):
                assert prompt not in prompts
                prompts.add(prompt)
            cells[a["statement_count"], int(a["answer"])] += 1
        assert cells == Counter({(n, v): multiplicity for n in LENGTHS for v in range(20, 61)})
        prior |= shapes
        prior_worlds |= worlds
        result[split] = {"worlds": len(worlds), "bilingual_rows": len(en) + len(uk),
                         "worlds_per_exact_length_answer_cell": multiplicity}
    return result


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), indent=2, sort_keys=True))
