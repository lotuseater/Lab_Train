"""Held bilingual depth-4/5 proof controls with matched gate ownership."""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reasoning-formal-curve-20261225/training-shortcuts"))
from audit import load
from feature_audit import logic_parts

SEED = 10332
SOURCE = "c4ce02682f4f2dfc1b72dc5e3fdfcfe860b925ef"
ROOT = "reasoning-formal-curve-20261225/"
BANKS = ("reasoning-logic-v2-20261222/data/train.jsonl.gz",
         "reasoning-logic-v3-20261223/data/train.jsonl.gz",
         ROOT + "w72/train.jsonl.gz", ROOT + "w72-tollens/data/train.jsonl.gz",
         ROOT + "training-shortcuts/data/feature-twins-train.jsonl.gz",
         *(ROOT + f"training-shortcuts/data/logic-depth-{d}.jsonl.gz" for d in range(1, 6)))
TRAITS = tuple(zip(
    ("calm patient alert bold gentle tidy careful punctual practical quiet honest reliable "
     "curious cheerful modest helpful steady friendly inventive precise polite sincere lively "
     "flexible thoughtful dutiful playful agile prompt observant persistent candid fair "
     "artistic quick adaptable thorough reserved generous graceful methodical diligent "
     "decisive resourceful energetic").split(),
    ("спокій терплячість пильність сміливість лагідність охайність обачність пунктуальність практичність мовчазність "
     "чесність надійність допитливість життєрадісність скромність чуйність врівноваженість привітність винахідливість "
     "точність ввічливість щирість жвавість гнучкість розважливість сумлінність грайливість спритність оперативність "
     "спостережливість наполегливість відвертість справедливість артистичність швидкість адаптивність ретельність "
     "стриманість щедрість граційність методичність старанність рішучість кмітливість енергійність").split(),
    strict=True,
))
PEOPLE = (("Ada", "Omar"), ("Nia", "Rem"), ("Lada", "Miro"), ("Vera", "Samir"))
VERDICTS = {"en": {"true": "true", "false": "false", "unknown": "unknown"},
            "uk": {"true": "істина", "false": "хиба", "unknown": "невідомо"}}


def digest(value):
    return sha256(repr(value).encode()).hexdigest()


def ancestor_rules(rules, goal):
    active = {goal}
    while True:
        enlarged = active | {n for inputs, head, _ in rules if head in active for n in inputs}
        if active == enlarged:
            return [(tuple(inputs), head, positive) for inputs, head, positive in rules if head in active]
        active = enlarged


def composition(rules, goal):
    relevant = ancestor_rules(rules, goal)
    distance = {goal: 0}
    level = {goal}
    while level:
        candidates = {n for premises, head, _ in relevant if head in level for n in premises} - distance.keys()
        for n in candidates:
            distance[n] = min(distance[head] for premises, head, _ in relevant
                              if head in distance and n in premises) + 1
        level = candidates
    return tuple(sorted((distance[h], len(p), sign, tuple(sorted(distance[n] for n in p)))
                        for p, h, sign in relevant))


def topology(rules, goal):
    # Directed incidence graph, with separate premise and conclusion edges.
    material = ancestor_rules(rules, goal)
    edges = defaultdict(list)
    colors = {("t", goal): "query"}
    for i, (premises, head, sign) in enumerate(material):
        rule, target = ("r", i), ("t", head)
        colors[rule] = f"rule/{len(premises)}/{sign}"
        colors.setdefault(target, "trait")
        edges[rule].append(("head", target))
        edges[target].append(("incoming", rule))
        for n in premises:
            node = ("t", n)
            colors.setdefault(node, "trait")
            edges[rule].append(("premise", node))
            edges[node].append(("outgoing", rule))
    for _ in range(len(colors)):
        colors = {node: digest((color, sorted((role, colors[n]) for role, n in edges[node])))
                  for node, color in colors.items()}
    return digest(sorted(colors.values()))


def inventory():
    signatures, files = set(), {}
    for path in BANKS:
        raw = subprocess.check_output(["git", "show", f"{SOURCE}:{path}"], cwd=HERE)
        count = 0
        for row in map(json.loads, gzip.decompress(raw).splitlines()):
            if row.get("subject") != "logic":
                continue
            asked, _, rules = logic_parts(row)
            signatures.add(composition(rules, asked["trait"]))
            signatures.add(composition([(p, h, True) for p, h, _ in rules], asked["trait"]))
            count += 1
        files[path] = dict(sha256=sha256(raw).hexdigest(), logic_rows=count)
    return signatures, files


def draw(rng, depth, positive):
    # Facts 0..8 include the required gate 0. Trait 9 is a disconnected filler.
    # A conjunction derives 10; every proof route must pass through it.
    rules = [((0, rng.randrange(1, 9)), 10, True)]
    index = 11
    support = list(range(1, 9))
    for _ in range(rng.randint(2, 6)):
        rules.append((tuple(rng.sample(range(1, 9), 2)), index, True))
        support.append(index)
        index += 1
    active = [10]
    for level in range(2, depth):
        layer = []
        width = 1 if level == depth - 1 else rng.randint(2, 4)
        for _ in range(width):
            if level == 2:
                alternatives = [(10, x) for x in support]
            else:
                alternatives = list({tuple(sorted((x, y))) for x, y in product(active, active + support) if x != y})
                alternatives.sort()
            for premises in rng.sample(alternatives, rng.randint(1, min(3, len(alternatives)))):
                rules.append((premises, index, True))
            layer.append(index)
            index += 1
        active = layer
    rules.append(((active[0],), index, positive))
    return ancestor_rules(rules, index), index


def bounded_depth(rules, facts, goal, positive, maximum):
    @lru_cache(None)
    def can_prove(node, sign, remaining):
        if sign and node in facts:
            return True
        return remaining > 0 and any(head == node and polarity == sign
                                     and all(can_prove(p, True, remaining - 1) for p in premises)
                                     for premises, head, polarity in rules)
    return next((d for d in range(maximum + 1) if can_prove(goal, positive, d)), None)


def wording(slot, fields, language, traits):
    if slot in {"r_fact", "r_not"}:
        who, name = fields["who"], traits[fields["trait"]]
        if language == "en":
            return f'{who} {"has" if slot == "r_fact" else "does not have"} the trait {name}.'
        return f'У записі про «{who}» {"є" if slot == "r_fact" else "немає"} риса «{name}».'.replace("немає риса", "немає риси")
    a, b = traits[fields["trait"]], traits[fields["trait2"]]
    if slot == "r_and":
        c = traits[fields["trait3"]]
        if language == "en":
            return f"A person with both {a} and {b} also has {c}."
        return f"Якщо людині притаманні «{a}» і «{b}», їй також притаманна риса «{c}»."
    if language == "en":
        return f'Anyone with {a} {"has" if slot == "r_if" else "does not have"} {b}.'
    return (f"Якщо людині притаманна риса «{a}», то їй "
            f'{"притаманна" if slot == "r_if" else "не притаманна"} риса «{b}».')


def render(module, statements, query, world, ident, lang, gold, traits):
    texts = [wording(slot, attrs, lang, traits) for slot, attrs in statements]
    name, trait = query[1]["who"], traits[query[1]["trait"]]
    question = (f"Judge the claim that {name} has {trait}. Answer true, false, or unknown." if lang == "en"
                else f"Оцініть твердження, що людині «{name}» притаманна риса «{trait}». Дайте відповідь: істина, хиба або невідомо.")
    record = module.materialize(world, world, "deep-composition", statements, texts, query,
                                question, [], gold, ())
    if lang == "uk":
        record["prompt"] = record["prompt"].removesuffix("Answer:") + "Відповідь:"
    return dict(record, id=ident)


def build(out):
    module = load("w72-tollens")
    protected, source_files = inventory()
    rng = random.Random(SEED)
    seen = set()
    out.mkdir(exist_ok=True, parents=True)
    files = {}
    for split, size in (("pilot", 24), ("confirmation", 200)):
        rows, keys, native = [], [], []
        for depth, index in product((4, 5), range(size)):
            positive = index % 2 == 0
            for _ in range(10000):
                rules, goal = draw(rng, depth, positive)
                composition_key = composition(rules, goal)
                signless = [(p, h, True) for p, h, _ in rules]
                if composition_key not in protected and composition(signless, goal) not in protected:
                    topo = topology(signless, goal)
                    if topo not in seen:
                        seen.add(topo)
                        break
            else:
                raise ValueError(f"insufficient novel topology at {depth}/{index}")
            world = f"deep-logic/{split}/{depth}/{index:03d}"
            anchor, other = PEOPLE[index % len(PEOPLE)]
            variables = sorted({0, 9, goal} | {n for p, h, _ in rules for n in (*p, h)})
            vocabulary = dict(zip(variables, rng.sample(TRAITS, len(variables)), strict=True))
            en = {n: value[0] for n, value in vocabulary.items()}
            rules_formal = []
            for p, end, sign in rules:
                if len(p) == 2:
                    rules_formal.append(("r_and", dict(trait=en[p[0]], trait2=en[p[1]], trait3=en[end])))
                else:
                    rules_formal.append(("r_if" if sign else "r_ifnot", dict(trait=en[p[0]], trait2=en[end])))
            base = [n for n in variables if 0 < n < 9]
            order = list(range(len(rules) + len(base) + 2))
            rng.shuffle(order)
            query = ("q_logic", dict(who=anchor, trait=en[goal]))
            for intact in (False, True):
                available = frozenset([*base, 0] if intact else [*base, 9])
                proof = bounded_depth(rules, available, goal, positive, depth)
                if proof != (depth if intact else None):
                    raise ValueError(f"unexpected proof depth: {world}")
                facts = [("r_fact", dict(who=anchor, trait=en[n])) for n in base]
                facts += [("r_fact", dict(who=anchor if intact else other, trait=en[0])),
                          ("r_fact", dict(who=other if intact else anchor, trait=en[9]))]
                combined = rules_formal + facts
                statements = [combined[i] for i in order]
                gold = ("true" if positive else "false") if intact else "unknown"
                if module.verdict(statements, anchor, en[goal]) != gold:
                    raise ValueError(f"CNF disagrees: {world}")
                for lng, column in (("en", 0), ("uk", 1)):
                    translated = {value[0]: value[column] for value in vocabulary.values()}
                    ident = f"{world}/{lng}/{int(intact)}"
                    record = render(module, statements, query, world, ident, lng, gold, translated)
                    rows.append(dict(id=ident, prompt=record["prompt"]))
                    keys.append(dict(id=ident, world_id=world, depth=depth, language=lng,
                                     answer=gold, intact=intact, polarity=positive, topology=topo,
                                     composition=digest(composition_key)))
                    if lng == "en":
                        native.append(record)
        rng.shuffle(rows)
        files[split] = {"input": module.write(out / f"{split}-input.jsonl.gz", rows),
                        "key": module.write(out / f"{split}-key.jsonl.gz", keys),
                        "native": module.write(out / f"{split}-english-oracle.jsonl.gz", native)}
    manifest = dict(seed=SEED, license="CC0-1.0", source="Original paired proof worlds", files=files,
                    train_scan_revision=SOURCE, train_scan=source_files,
                    unique_signless_topologies=len(seen), pilot_worlds_per_depth=24,
                    confirmation_worlds_per_depth=200)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def clean_replies(keys, predictions):
    known = {r["id"]: r for r in keys}
    chosen = {}
    for r in predictions:
        ident, raw = r["id"], r["answer"]
        if ident not in known or ident in chosen or not isinstance(raw, str):
            raise ValueError(f"invalid prediction: {ident}")
        chosen[ident] = raw.strip().casefold().removesuffix(".")
    return chosen


def score(keys, predictions):
    chosen = clean_replies(keys, predictions)
    pairs = defaultdict(list)
    cells = defaultdict(Counter)
    for r in keys:
        right = chosen.get(r["id"]) == VERDICTS[r["language"]][r["answer"]]
        stratum = f'{r["language"]}/depth-{r["depth"]}'
        cells[stratum].update(rows=1, correct=int(right), missing=int(r["id"] not in chosen))
        pairs[stratum, r["world_id"]].append(right)
    world_results = defaultdict(list)
    for (stratum, world), flags in pairs.items():
        if len(flags) != 2:
            raise ValueError(f"incomplete gold world: {world}")
        cells[stratum].update(pairs=1, both_right=int(all(flags)))
        world_results[world].append(all(flags))
    macro = {lang: sum(v["both_right"] / v["pairs"] for key, v in cells.items() if key.startswith(lang + "/")) /
             sum(key.startswith(lang + "/") for key in cells) for lang in VERDICTS}
    return dict(by_language_depth=cells, macro_depth_both_right=macro,
                bilingual_worlds=len(world_results), bilingual_worlds_complete=sum(
                    len(flags) == 2 and all(flags) for flags in world_results.values()))


def compare(keys, baseline, candidate):
    arms = [clean_replies(keys, replies) for replies in (baseline, candidate)]
    worlds = defaultdict(list)
    for r in keys:
        worlds[r["world_id"]].append(r)
    cells = defaultdict(Counter)
    for world, items in worlds.items():
        if len(items) != 4:
            raise ValueError(f"incomplete bilingual key: {world}")
        cell = cells[f"depth-{items[0]['depth']}"]
        if any(r["id"] not in arm for arm in arms for r in items):
            cell["missing"] += 1
            continue
        first, second = [all(arm[r["id"]] == VERDICTS[r["language"]][r["answer"]] for r in items)
                         for arm in arms]
        cell.update(matched=1, both=int(first and second), candidate_only=int(second and not first),
                    baseline_only=int(first and not second), neither=int(not first and not second))
    return cells


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--split", required=True, choices=("pilot", "confirmation"))
    scorer.add_argument("--predictions", required=True, type=Path)
    scorer.add_argument("--baseline", type=Path, help="Optional raw replies on the identical held IDs")
    args = cli.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        module = load("w72-tollens")
        keys = list(module.read(HERE / "data" / f"{args.split}-key.jsonl.gz"))
        predictions = list(module.read(args.predictions))
        result = score(keys, predictions)
        if args.baseline:
            result["paired_vs_baseline"] = compare(keys, module.read(args.baseline), predictions)
        print(json.dumps(result, indent=2, sort_keys=True))
