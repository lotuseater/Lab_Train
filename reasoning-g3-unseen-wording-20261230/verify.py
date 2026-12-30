"""Reparse visible text and independently compute signed entailment."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

WORD = r"([a-z]+)"
NAME = r"([A-Za-z]+)"
EN = [
    (rf"The register lists {NAME} under label {WORD}", "r_fact"),
    (rf"Every bearer of label {WORD} also carries label {WORD}", "r_if"),
    (rf"For bearers of label {WORD}, label {WORD} is present", "r_if"),
    (rf"For bearers of label {WORD}, label {WORD} is absent", "r_ifnot"),
    (rf"What if someone carries label {WORD}\? In that case they carry label {WORD}", "r_if"),
    (rf"What if someone carries label {WORD}\? In that case they do not carry label {WORD}", "r_ifnot"),
    (rf"It is not the case that this claim is untrue: every bearer of label {WORD} carries label {WORD}", "r_if"),
    (rf"It is not the case that this claim is untrue: every bearer of label {WORD} lacks label {WORD}", "r_ifnot"),
]
UK = [
    (rf"У реєстрі {NAME} записано під міткою {WORD}", "r_fact"),
    (rf"Кожен з міткою {WORD} також має мітку {WORD}", "r_if"),
    (rf"У носіїв мітки {WORD} наявна мітка {WORD}", "r_if"),
    (rf"У носіїв мітки {WORD} відсутня мітка {WORD}", "r_ifnot"),
    (rf"Що, як людина має мітку {WORD}\? Тоді вона має мітку {WORD}", "r_if"),
    (rf"Що, як людина має мітку {WORD}\? Тоді вона не має мітки {WORD}", "r_ifnot"),
    (rf"Неправда, що це твердження хибне: кожен з міткою {WORD} має мітку {WORD}", "r_if"),
    (rf"Неправда, що це твердження хибне: кожен з міткою {WORD} не має мітки {WORD}", "r_ifnot"),
]


def load(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def parse(row):
    lang = row["wording"]["language"]
    prompt = row["prompt"].encode()
    last = 0
    statements, nonfocus = [], []
    for i, end in enumerate(row["statement_ends"]):
        visible = prompt[last:end].decode().strip()
        (template, slot, m), = [(j, s, m) for j, (p, s) in enumerate(EN if lang == "en" else UK)
                                if (m := re.fullmatch(p + r"\.", visible))]
        if i != row["focus"]:
            assert template in (0, 1)
            nonfocus.append(visible)
        else:
            assert template == {"neutral": 2, "interrogative": 4, "double": 6}[row["style"]] + row["sign"]
        fields = ("who", "trait") if slot == "r_fact" else ("trait", "trait2")
        statements.append([slot, dict(zip(fields, m.groups(), strict=True))])
        last = end
    question = prompt[last:row["question_end"]].decode().strip()
    pat = (rf"Does {NAME} carry label {WORD}\?" if lang == "en" else rf"Чи має {NAME} мітку {WORD}\?")
    who, trait = re.fullmatch(pat, question).groups()
    assert statements == row["statements"] and ["q_logic", {"who": who, "trait": trait}] == row["question"]
    assert prompt[row["question_end"]:].decode() == ("\nAnswer:" if lang == "en" else "\nВідповідь:")
    return statements, who, trait, (nonfocus, question)


def solve(statements, who, goal):
    facts = {f["trait"] for op, f in statements if op == "r_fact" and f["who"] == who}
    incoming = defaultdict(list)
    for op, f in statements:
        if op in ("r_if", "r_ifnot"):
            incoming[f["trait2"]].append((f["trait"], op == "r_ifnot"))

    def trace(trait, sign, path):
        if trait in path:
            return None
        depths = [0] if not sign and trait in facts else []
        for parent, negative in incoming[trait]:
            if sign == negative:
                d = trace(parent, False, path | {trait})
                if d is not None:
                    depths.append(d + 1)
        return min(depths) if depths else None

    a, b = [trace(goal, sign, set()) for sign in (False, True)]
    assert (a is None) != (b is None)
    return ("true", a) if b is None else ("false", b)


def role_shape(row):
    """Name/order-invariant shape for disjoint directed-chain Native rows."""
    question = row.get("question")
    if not question or question[0] != "q_logic":
        return None
    statements = row.get("statements", ())
    if any(op not in ("r_fact", "r_if", "r_ifnot") for op, _ in statements):
        return None
    edge, heads, roots = {}, set(), {}
    for op, f in statements:
        a = f["trait"]
        if op == "r_fact":
            if a in roots:
                return None
            roots[a] = f["who"]
        elif a in edge or f["trait2"] in heads:
            return None
        else:
            edge[a] = f["trait2"]
            heads.add(f["trait2"])
    if heads & roots.keys():
        return None
    used, shapes = set(), []
    for root, person in roots.items():
        chain, n = [], root
        while n in edge:
            if n in used:
                return None
            used.add(n)
            chain.append(n)
            n = edge[n]
        chain.append(n)
        pos = chain.index(question[1]["trait"]) if question[1]["trait"] in chain else -1
        shapes.append((person == question[1]["who"], len(chain) - 1, pos))
    return tuple(sorted(shapes)) if len(used) == len(edge) else None


def verify(data):
    manifest = json.loads((data / "MANIFEST.json").read_bytes())
    for name, pin in manifest["files"].items():
        assert hashlib.sha256((data / name).read_bytes()).hexdigest() == pin["sha256"]
        assert len(load(data / name)) == pin["rows"]
    rows, cells, pairs, shapes = {}, Counter(), defaultdict(list), set()
    for lang in ("en", "uk"):
        native = load(data / f"held_{lang}.jsonl.gz")
        assert load(data / f"held_{lang}-input.jsonl.gz") == [{k: r[k] for k in ("id", "prompt")} for r in native]
        for row in native:
            assert row["id"] not in rows
            rows[row["id"]] = row
            statements, who, trait, nonfocus = parse(row)
            assert solve(statements, who, trait) == (row["answer"], row["proof_depth"])
            pairs[row["world_id"], row["sign"]].append((row, nonfocus))
            cells[lang, row["sign"], row["style"]] += 1
            if row["style"] == "neutral" and lang == "en" and not row["sign"]:
                shape = role_shape(row)
                assert shape is not None and shape not in shapes
                shapes.add(shape)
    for variants in pairs.values():
        for row, other in variants:
            assert row["formal"] == variants[0][0]["formal"]
            assert row["focus"] == variants[0][0]["focus"]
            same_lang = [o for r, o in variants if r["wording"]["language"] == row["wording"]["language"]]
            assert len(same_lang) == 3 and all(o == other for o in same_lang)
        assert len(variants) == 6
    assert len({r["prompt"] for r in rows.values()}) == 2304
    assert len(cells) == 12 and set(cells.values()) == {192}
    return {"rows": len(rows), "independent_world_shapes": len(shapes), "rows_per_cell": 192}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), indent=2, sort_keys=True))
