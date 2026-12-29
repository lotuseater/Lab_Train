"""Build and score signed consequences that must hold under both possible cases."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
# The shared conclusion is a concrete civilian instruction or outcome.
DOMAINS = (
    (
        ("The library prepares a reading-room handoff.", "The return cart stays downstairs.", "The return cart does not stay downstairs."),
        ("Бібліотека готує передачу зміни в читальній залі.", "Візок для повернених книжок залишається внизу.", "Візок для повернених книжок не залишається внизу."),
    ),
    (
        ("The print studio plans a sorting shift.", "The drying rack stays in the studio.", "The drying rack does not stay in the studio."),
        ("Друкарська студія планує зміну для сортування.", "Сушильна стійка залишається в студії.", "Сушильна стійка не залишається в студії."),
    ),
    (
        ("The community garden checks its workshop arrangements.", "The seed trays remain under cover.", "The seed trays do not remain under cover."),
        ("Громадський сад перевіряє підготовку до майстерні.", "Лотки з насінням залишаються під накриттям.", "Лотки з насінням не залишаються під накриттям."),
    ),
    (
        ("The theatre prepares a rehearsal handoff.", "The spare scores stay in the hall.", "The spare scores do not stay in the hall."),
        ("Театр готує передачу зміни після репетиції.", "Запасні ноти залишаються в залі.", "Запасні ноти не залишаються в залі."),
    ),
)
LABELS = {
    "en": ("Verdict", "Plan A", "Plan B", {"true": "true", "false": "false", "unknown": "unknown"}),
    "uk": ("Висновок", "План A", "План B", {"true": "так", "false": "ні", "unknown": "невідомо"}),
}
EN_RULE = r"^Mark ([A-Z]) implies mark ([A-Z])\.$"
UK_RULE = r"^Якщо є ([A-Z]), то є ([A-Z])\.$"


def render(domain, language, chain_rules, final_rules, order, doc_order):
    setting, positive, negative = DOMAINS[domain][language == "uk"]
    if language == "en":
        header = ("Exactly one plan will be used, A or B. It has not been announced which. "
                  "Plan A applies exactly when mark A is present. Plan B applies exactly when mark B is present. "
                  "Read each note below as a conditional rule.")
        link = "Mark {} implies mark {}."
        end = "With mark {}, the following holds: {}"
        question = (f'Consider the statement "{positive}" Does it hold for every allowed plan, '
                    "fail for every allowed plan, or depend on which plan is used? Give three lines. "
                    "Use Verdict: true, false, or unknown. Then give Plan A: true or false and Plan B: true or false on separate lines.")
    else:
        header = ("Буде використано рівно один із двох планів, A або B. Який саме, ще не оголошено. "
                  "Позначки A і B означають відповідні плани. Кожна примітка задає умовне правило.")
        link = "Якщо є {}, то є {}."
        end = "Якщо є {}: {}"
        question = (f'Розгляньте твердження «{positive}» Воно істинне для обох можливих планів, '
                    "хибне для обох чи залежить від плану? Дайте три рядки. "
                    "У першому запишіть Висновок: так, ні або невідомо. "
                    "Далі в окремих рядках запишіть План A: так або ні та План B: так або ні.")
    rules = [link.format(*rule) for rule in chain_rules]
    rules.extend(end.format(atom, positive if sign else negative) for atom, sign in final_rules)
    paragraphs = [rules[i] for i in order]
    if doc_order:
        return "\n".join((setting, *paragraphs, header, question))
    return "\n".join((setting, header, *paragraphs, question))


def satisfiable(clauses, assumptions):
    """Propositional model existence by unit propagation and branching."""
    assignment = list(assumptions)
    assigned = set()
    while assignment:
        literal = assignment.pop()
        if -literal in assigned:
            return False
        if literal in assigned:
            continue
        assigned.add(literal)
        reduced = []
        for clause in clauses:
            if literal in clause:
                continue
            rest = tuple(v for v in clause if v != -literal)
            if not rest:
                return False
            reduced.append(rest)
        clauses = reduced
        assignment.extend(clause[0] for clause in clauses if len(clause) == 1 and clause[0] not in assignment)
    if not clauses:
        return True
    choice = min(clauses, key=len)[0]
    return satisfiable(clauses, [choice]) or satisfiable(clauses, [-choice])


def visible_models(prompt, domain, lang):
    _, yes, no = DOMAINS[domain][lang == "uk"]
    if lang == "en":
        expected = "Exactly one plan will be used, A or B."
        terminal = r"^With mark ([A-Z]), the following holds: (.+)$"
        links = EN_RULE
    else:
        expected = "Буде використано рівно один із двох планів, A або B."
        terminal = r"^Якщо є ([A-Z]): (.+)$"
        links = UK_RULE
    if expected not in prompt:
        raise ValueError("missing case constraint")

    def symbol(atom):
        return ord(atom) - ord("A") + 1

    clauses = [(1, 2), (-1, -2)]
    for left, right in re.findall(links, prompt, re.MULTILINE):
        clauses.append((-symbol(left), symbol(right)))
    signs = {yes: 27, no: -27}
    finals = re.findall(terminal, prompt, re.MULTILINE)
    if len(finals) != 4:
        raise ValueError("missing visible conclusions")
    for left, right in finals:
        clauses.append((-symbol(left), signs[right]))
    results = []
    for assumptions in ([], [1], [2]):
        true = satisfiable(clauses, [*assumptions, 27])
        false = satisfiable(clauses, [*assumptions, -27])
        if not (true or false):
            raise ValueError("inconsistent case")
        results.append("unknown" if true and false else "true" if true else "false")
    return results


def latent(chain, finals, start):
    active = {start}
    steps = 0
    while True:
        outcomes = {sign for symbol, sign in finals if symbol in active}
        if len(outcomes) == 1:
            return ("true" if outcomes.pop() else "false"), steps + 1
        updated = active | {right for left, right in chain if left in active}
        if updated == active:
            raise ValueError("missing or contradictory conclusion under a plan")
        active = updated
        steps += 1


def write(path, rows):
    blob = gzip.compress("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                 for r in rows).encode(), mtime=0)
    path.write_bytes(blob)
    return dict(rows=len(rows), sha256=hashlib.sha256(blob).hexdigest())


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def build(out):
    rng = random.Random(9832)
    rows, keys = [], []
    shortcuts = defaultdict(Counter)
    for domain, depth, repetition in product(range(4), range(1, 6), range(3)):
        world = f"case-proof-{len(rows) // 8 + 1:03}"
        other_depth = depth % 5 + 1
        names = rng.sample(list("CDEFGHJKMNPRSTUVWXYZ"), depth + other_depth)
        first = ["A", *names[:depth - 1]]
        second = ["B", *names[depth - 1:depth + other_depth - 2]]
        unused_a, unused_b = names[-2:]
        chain = list(zip(first, first[1:])) + list(zip(second, second[1:]))
        order = list(range(len(chain) + 4))
        rng.shuffle(order)
        for language, positive_a, positive_b in product(LABELS, (False, True), (False, True)):
            finals = ((first[-1], positive_a), (unused_a, not positive_a),
                      (second[-1], positive_b), (unused_b, not positive_b))
            a, path_a = latent(chain, finals, "A")
            b, path_b = latent(chain, finals, "B")
            if (path_a, path_b) != (depth, other_depth):
                raise ValueError("wrong proof depths")
            gold = [a if a == b else "unknown", a, b]
            prompt = render(domain, language, chain, finals, order, repetition == 2)
            if visible_models(prompt, domain, language) != gold:
                raise ValueError(f"independent visible CNF disagrees: {world}/{language}")
            ident = f"{world}-{language}-{int(positive_a)}{int(positive_b)}"
            rows.append(dict(id=ident, prompt=prompt))
            keys.append(dict(id=ident, world=world, language=language, depths=[path_a, path_b], gold=gold))
            for cell in ("all", language, f"depth-{max(path_a, path_b)}", f"domain-{domain}"):
                shortcuts[cell].update(rows=1, first_plan=a == gold[0], second_plan=b == gold[0],
                                       always_unknown=gold[0] == "unknown")
    if len({r["prompt"] for r in rows}) != len(rows):
        raise ValueError("duplicate held prompt")
    rng.shuffle(rows)
    out.mkdir(exist_ok=True, parents=True)
    files = {"held-input.jsonl.gz": write(out / "held-input.jsonl.gz", rows),
             "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys)}
    manifest = dict(license="CC0-1.0", split="held", worlds=len(keys) // 8, files=files,
                    provenance="Original Ukrainian and English signed case proofs", shortcuts=shortcuts)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def evaluate(keys, predictions):
    index = {r["id"]: r for r in keys}
    output = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in index or ident in output or not isinstance(answer, str):
            raise ValueError(f"invalid prediction: {ident}")
        output[ident] = answer
    fields, groups = defaultdict(Counter), defaultdict(list)
    for ident, row in index.items():
        language = row["language"]
        first, second, third, labels = LABELS[language]
        choices = "|".join(labels.values())
        signs = f"{labels['true']}|{labels['false']}"
        match = re.fullmatch(rf"{first}: ({choices})\r?\n{second}: ({signs})\r?\n{third}: ({signs})",
                             output.get(ident, "").strip())
        expected = [labels[x] for x in row["gold"]]
        actual = list(match.groups()) if match else [None] * 3
        for cell in ("all", language, f"depth-{max(row['depths'])}", row["gold"][0]):
            fields[cell].update(rows=1, missing=ident not in output, verdict=actual[0] == expected[0],
                                plan_a=actual[1] == expected[1], plan_b=actual[2] == expected[2],
                                complete=actual == expected)
        groups[row["world"], language].append(actual == expected)
    worlds = Counter()
    for world in {r["world"] for r in keys}:
        uk, en = all(groups[world, "uk"]), all(groups[world, "en"])
        worlds["both" if uk and en else "uk_only" if uk else "en_only" if en else "neither"] += 1
    return dict(fields=fields, worlds=worlds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(evaluate(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
