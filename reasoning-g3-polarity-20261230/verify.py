"""Reparse the actual bilingual statements and audit matched arms."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

# The verifier recognizes complete sentences and interprets their scope.
P = r"([A-Za-z]+)"
WORD = r"([a-z]+)"
EN = [
    (rf"Who has the {WORD} badge\? Every such person has the {WORD} badge", "r_if", ("trait", "trait2")),
    (rf"Who has the {WORD} badge\? Every such person lacks the {WORD} badge", "r_ifnot", ("trait", "trait2")),
    (rf"{P} does not have the {WORD} badge", "r_not", ("who", "trait")),
    (rf"(?:Without doubt, )?{P} has the {WORD} badge", "r_fact", ("who", "trait")),
    (rf"{P} is not without the {WORD} badge", "r_fact", ("who", "trait")),
    (rf"Anyone with the {WORD} badge does not have the {WORD} badge", "r_ifnot", ("trait", "trait2")),
    (rf"Anyone with the {WORD} badge has the {WORD} badge(?: without exception)?", "r_if", ("trait", "trait2")),
    (rf"Anyone with the {WORD} badge is not without the {WORD} badge", "r_if", ("trait", "trait2")),
]
UK = [
    (rf"У кого є позначка {WORD}\? У кожного з них є позначка {WORD}", "r_if", ("trait", "trait2")),
    (rf"У кого є позначка {WORD}\? У кожного з них немає позначки {WORD}", "r_ifnot", ("trait", "trait2")),
    (rf"У {P} немає позначки {WORD}", "r_not", ("who", "trait")),
    (rf"У {P} є позначка {WORD}(?:, без сумніву)?", "r_fact", ("who", "trait")),
    (rf"У {P} не може не бути позначки {WORD}", "r_fact", ("who", "trait")),
    (rf"Хто має позначку {WORD}, той не має позначки {WORD}", "r_ifnot", ("trait", "trait2")),
    (rf"Хто має позначку {WORD}, той має позначку {WORD}(?:, без винятку)?", "r_if", ("trait", "trait2")),
    (rf"Хто має позначку {WORD}, той не може не мати позначки {WORD}", "r_if", ("trait", "trait2")),
]
CUE = {"en": r"\b(?:not|without|lacks)\b", "uk": r"\b(?:не|немає|без|неправда)\b"}


def read(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def parse(row):
    lang = row["wording"]["language"]
    lines, counts = [], Counter()
    prompt = row["prompt"].encode()
    start = 0
    for end in row["statement_ends"]:
        clause = prompt[start:end].decode().strip()
        (match, slot, keys), = [(m, s, k) for pattern, s, k in (EN if lang == "en" else UK)
                                if (m := re.fullmatch(pattern + r"\.", clause))]
        lines.append([slot, dict(zip(keys, match.groups(), strict=True))])
        cue = len(re.findall(CUE[lang], clause, flags=re.IGNORECASE))
        counts[f"{lang}/{slot}/{cue}"] += 1
        start = end
    assert lines == row["statements"]
    sentence = prompt[start:row["question_end"]].decode().strip()
    q = rf"Does {P} have the {WORD} badge\?" if lang == "en" else rf"Чи є у {P} позначка {WORD}\?"
    name, target = re.fullmatch(q, sentence).groups()
    assert row["question"] == ["q_logic", {"who": name, "trait": target}]
    present = {f["trait"] for op, f in lines if op == "r_fact" and f["who"] == name}
    denied = {f["trait"] for op, f in lines if op == "r_not" and f["who"] == name}
    for op, f in lines:
        if op in ("r_if", "r_ifnot") and f["trait"] in present:
            (present if op == "r_if" else denied).add(f["trait2"])
    assert not present & denied
    answer = "true" if target in present else "false" if target in denied else "unknown"
    assert answer == row["answer"] != "unknown"
    return counts


def verify(root):
    manifest = json.loads((root / "MANIFEST.json").read_bytes())
    arms, stats = {}, {}
    for name, pin in manifest["files"].items():
        path = root / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
        arm = name.split("-")[0]
        rows = read(path)
        assert len(rows) == pin["rows"] == len({r["id"] for r in rows}) == 864
        assert len({r["prompt"] for r in rows}) == 864
        arms[arm] = rows
        by_pair, cues = defaultdict(list), Counter()
        for item in rows:
            cues.update(parse(item))
            by_pair[item["world_id"], item["wording"]["language"]].append(item)
        for a, b in by_pair.values():
            assert a["answer"] != b["answer"] and a["question"] == b["question"]
            assert Counter(a["prompt"].split()) == Counter(b["prompt"].split())
            flipped = [(s[0], t[0]) for s, t in zip(a["statements"], b["statements"], strict=True) if s != t]
            assert len(flipped) == 2 and all(x != y for x, y in flipped)
            assert [v for _, v in a["statements"]] == [v for _, v in b["statements"]]
        stats[arm] = {"rows": len(rows), "worlds": len(by_pair) // 2, "pairs": len(by_pair), "cues": cues}
    for plain, crossed in zip(arms["plain"], arms["crossed"], strict=True):
        delta = {k for k in plain if plain[k] != crossed[k]}
        assert delta <= {"prompt", "question_end", "statement_ends"}
        if plain["family"] == "fact-cue0":
            assert not delta
    return stats


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), indent=2, sort_keys=True))
