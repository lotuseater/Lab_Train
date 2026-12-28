"""Build independent bilingual operand twins and evidence certificates."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
LANGS = ("en", "uk")
CELLS = tuple(product((0, 1), repeat=4))
ATOM = r"[A-Z]{2}[2-9]"
LABELS = {"en": {"true": "true", "false": "false", "unknown": "unknown"},
          "uk": {"true": "істина", "false": "хиба", "unknown": "невідомо"}}
FAMILIES = {
    "shared-check": ("Instrument bench log", "Журнал перевірок приладів"),
    "alternative-proof": ("Print stencil notebook", "Зошит перевірок друкарських трафаретів"),
    "linked-release": ("Display cabinet log", "Журнал перевірок виставкової шафи"),
}


def load_module(path, name):
    import sys
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


OLD = HERE.parent / "coverage-20261228"
logic = load_module(OLD / "graph.py", "coverage_logic")


class Network:
    def __init__(self):
        self.next = 0
        self.rules = []

    def atom(self):
        self.next += 1
        return self.next

    def derive(self, premises):
        result = self.atom()
        self.rules.append((tuple(premises), result))
        return result

    def chain(self, start, count):
        for _ in range(count):
            start = self.derive([start])
        return start


def template(family, shape):
    main0, main1, side0, side1, shared = shape
    graph = Network()
    starts = [graph.atom() for _ in range(2)]
    stamps = [graph.atom() for _ in range(2)]
    neutral = graph.atom()
    common = graph.chain(neutral, shared)
    supports = []
    guards = []
    if family == "linked-release":
        latch = graph.derive([starts[0], common])
        graph.rules.append(((starts[1], common), latch))
    for i, (main, side) in enumerate(zip((main0, main1), (side0, side1), strict=True)):
        root = starts[i]
        if family == "shared-check":
            supports.append(graph.derive([graph.chain(root, main), common]))
            guards.append(graph.chain(stamps[i], side))
        elif family == "alternative-proof":
            a = graph.chain(root, main)
            b = graph.derive([root, common])
            support = graph.derive([a])
            graph.rules.append(((b,), support))
            supports.append(support)
            guards.append(graph.chain(stamps[i], side))
        else:
            supports.append(graph.chain(root, main))
            checked = graph.derive([stamps[i], latch])
            guards.append(graph.chain(checked, side - 1))
    query = graph.atom()
    return graph, starts, stamps, neutral, supports, guards, query


def label(state, query):
    return "true" if query in state else "false" if "-" + query in state else "unknown"


def render(lang, family, facts, rules, query):
    en = lang == "en"
    heading = FAMILIES[family][LANGS.index(lang)]
    visible = ("Present entries: " if en else "Наявні записи: ") + " / ".join(facts)
    lines = []
    for i, (premises, result) in enumerate(rules, 1):
        antecedents = (" plus " if en else " і ").join(premises)
        result = (("not " if en else "не ") + result[1:]) if result.startswith("-") else result
        line = (f"Rule {i}: {antecedents} supports {result}." if en else
                f"Правило {i}: якщо {antecedents}, то {result}.")
        lines.append(line)
    if en:
        question = (f"Decide whether {query} follows. Every listed condition is required. "
                    "Use true if it follows, false if its opposite follows, unknown otherwise. "
                    "Write the verdict on line one. If decisive, give the rule numbers in application order "
                    "on line two (example: 4, 2). If unknown, give one missing code per exit on line two "
                    "(example: 4=AB2, 2=CD3). Then explain briefly in English.")
    else:
        question = (f"Чи випливає {query}? Усі умови потрібні. "
                    "Перший рядок: «істина» для висновку, «хиба» для його заперечення, інакше «невідомо». "
                    "Другий: номери правил у порядку застосування (4, 2) або для невідомого "
                    "по відсутньому коду кожного правила висновку (4=AB2, 2=CD3). "
                    "Далі коротке пояснення українською.")
    return "\n".join((heading, visible, *lines, question))


def parse(prompt):
    _, recorded, *lines, question = prompt.splitlines()
    en = recorded.startswith("Present entries: ")
    assert en or recorded.startswith("Наявні записи: ")
    facts = tuple(re.findall(ATOM, recorded))
    query = re.findall(ATOM, question)[0]
    pattern = (r"Rule (\d+): (.+) supports (.+)\." if en else
               r"Правило (\d+): якщо (.+), то (.+)\.")
    rules = []
    for i, line in enumerate(lines, 1):
        number, premise, result = re.fullmatch(pattern, line).groups()
        operands = tuple(premise.split(" plus " if en else " і "))
        prefix = "not " if en else "не "
        result = "-" + result[len(prefix):] if result.startswith(prefix) else result
        if i != int(number) or not all(re.fullmatch(ATOM, p) for p in operands):
            raise ValueError("malformed premise")
        if not re.fullmatch("-?" + ATOM, result):
            raise ValueError("malformed result")
        rules.append((operands, result))
    return facts, rules, query


def generate():
    rng = random.Random(734729)
    words = [a + b + n for a in "BCEFGHJKMNPQRTV" for b in "ADEFGHJKMNPQRTV" for n in "23456789"]
    for family in FAMILIES:
        # Every family has 16 different topology tuples, even after renaming.
        length_pairs = ((1, 1), (1, 2), (2, 2))
        shapes = [(*main, *side, shared) for main, side, shared in product(length_pairs, length_pairs, (1, 2))]
        rng.shuffle(shapes)
        for world, shape in enumerate(shapes[:16]):
            graph, starts, stamps, neutral, supports, guards, query = template(family, shape)
            codes = rng.sample(words, graph.next)
            sym = {i: v for i, v in enumerate(codes, 1)}
            order = rng.sample(range(len(graph.rules)+2), len(graph.rules)+2)
            group = f"operand-dev-{family}-{world:02d}"
            for branch, fact, swap, sign in CELLS:
                facts = tuple(sym[x] for x in (starts[branch], stamps[fact], neutral))
                exits = [((supports[i], guards[i ^ swap]), query if i ^ sign == 0 else -query) for i in (0, 1)]
                all_rules = graph.rules + exits
                rules = [(tuple(sym[x] for x in ps), ("-" if target < 0 else "") + sym[abs(target)])
                         for idx in order for ps, target in (all_rules[idx],)]
                target = sym[query]
                depths, used = logic.closure(facts, rules)
                verdict = label(depths, target)
                expected = ("true" if branch ^ sign == 0 else "false") if fact == branch ^ swap else "unknown"
                if verdict != expected or logic.oracle(facts, rules, target) != expected:
                    raise ValueError("oracle disagreement on binding")
                active_query = "-" + target if verdict == "false" else target
                proof = list(logic.proof_order(active_query, used, rules))
                missing = {str(i): [p for p in premises if p not in depths]
                           for i, (premises, result) in enumerate(rules, 1) if result.lstrip("-") == target}
                for lang in LANGS:
                    suffix = "".join(map(str, (branch, fact, swap, sign)))
                    ident = f"{group}-{lang}-{suffix}"
                    prompt = render(lang, family, facts, rules, target)
                    if parse(prompt) != (facts, rules, target):
                        raise ValueError("text does not reconstruct")
                    key = {"id": ident, "language": lang, "group_id": group, "family": family,
                           "cell": [branch, fact, swap, sign], "verdict": verdict, "query": target,
                           "facts": facts, "rules": rules, "reference_proof": proof, "exit_missing": missing,
                           "depth": depths.get(active_query)}
                    yield {"id": ident, "prompt": prompt}, key


def audit(rows):
    groups, evidence = defaultdict(dict), defaultdict(Counter)
    bags = {}
    result = Counter()
    for row, key in rows:
        g = key["group_id"], key["language"]
        cell = tuple(key["cell"])
        if cell in groups[g]:
            raise ValueError("duplicate contrast")
        groups[g][cell] = key
        bags[g, cell] = Counter(re.findall(r"\w+|[^\w\s]", row["prompt"]))
        result[key["verdict"]] += 1
        facts, rules, query = parse(row["prompt"])
        if logic.oracle(facts, rules, query) != key["verdict"]:
            raise ValueError("bad visible oracle")
        # Both signed exits depend on a derived operand, unlike #244's raw fact guards.
        producers = {rule[1] for rule in rules}
        if any(p[1] not in producers or p[1] in facts for p, q in rules if q.lstrip("-") == query):
            raise ValueError("unrelayed exit guard")
        state, _ = logic.closure(facts, [(p[:1], q) for p, q in rules])
        result["first_only_correct"] += label(state, query) == key["verdict"]
        evidence[g, facts][key["verdict"]] += 1
    result["evidence_only_ceiling"] = sum(max(x.values()) for x in evidence.values())
    for group, grid in groups.items():
        if set(grid) != set(CELLS):
            raise ValueError("incomplete world")
        for (b, f, w, s), key in grid.items():
            if w == 0:
                other = grid[b, f, 1, s]
                if bags[group, (b, f, w, s)] != bags[group, (b, f, 1, s)]:
                    raise ValueError("operand edit changed the surface multiset")
                zip_rules = zip(key["rules"], other["rules"], strict=True)
                if not all((a[0], t) == (c[0], u) for (a, t), (c, u) in zip_rules):
                    raise ValueError("swap changed first-antecedent graph")
                result["operand_pairs"] += 1
                if (key["verdict"] == "unknown") == (other["verdict"] == "unknown"):
                    raise ValueError("swap did not toggle entailment")
            if b == 0:
                result["branch_pairs"] += 1
                if (key["verdict"] == "unknown") == (grid[1, f, w, s]["verdict"] == "unknown"):
                    raise ValueError("branch did not toggle entailment")
    result["worlds"] = len(groups) // 2
    result["rows"] = len(rows)
    return result


def bytes_for(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()


def build(out):
    rows = list(generate())
    counts = audit(rows)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, records in (("input", (r for r, _ in rows)), ("key", (k for _, k in rows))):
        path = out / f"dev-{name}.jsonl.gz"
        path.write_bytes(gzip.compress(bytes_for(records), mtime=0))
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    path = out / "MANIFEST.json"
    path.write_bytes(bytes_for([{"license": "CC0-1.0", "seed": 734729, "split": "development",
                                 "audit": counts, "files": files,
                                 "oracle_source_sha256": hashlib.sha256((OLD/"graph.py").read_bytes()).hexdigest(),
                                 "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
