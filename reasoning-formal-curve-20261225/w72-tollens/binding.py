"""Held matched quartets for person binding in conjunctive modus tollens."""

import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import random
import re

from build import HERE, W72, materialize, read, sentence, sha, write

PARENT_PINS = {
    "train.jsonl.gz": "4a41635a5fe7d6ee322ea6baf9ff50075a972f3226c7ff2e20ce9a4ed5d5c48f",
    "held-key.jsonl.gz": "9ef42f0f3d4b86d317eab4fc9d8043af1387dfafc60ff093d9fa3dbba4a570a2",
    "path-control-key.jsonl.gz": "527291c467c58975f68a8b9d8d54bc0d88a0573cc2c495503815940589f46c3a",
}
PEOPLE = (
    ("Nia", "Rem"), ("Lada", "Miro"), ("Tess", "Oren"), ("Vera", "Samir"), ("Anya", "Leif"),
)
SETS = (
    ("careful", "tidy", "patient", "quiet", "methodical", "observant", "calm", "punctual", "generous"),
    ("curious", "helpful", "alert", "reliable", "cheerful", "focused", "steady", "friendly", "modest"),
    ("thrifty", "lively", "graceful", "polite", "bold", "sincere", "quick", "diligent", "thoughtful"),
    ("artistic", "gentle", "practical", "adaptable", "precise", "resourceful", "energetic", "decisive", "flexible"),
)
PLACES = ("library", "community workshop", "garden club", "theatre group")
# These are held-only wording families. Each index chooses one coherent register.
FORMS = {
    "r_and": (
        "The {place} uses this rule: whoever is both {trait} and {trait2} is {trait3}.",
        "For this {place}, having the two traits {trait} and {trait2} together guarantees being {trait3}.",
        "In the {place} notes, any person described as {trait} as well as {trait2} also counts as {trait3}.",
        "A rule in the {place} says that a person with both descriptions, {trait} and {trait2}, is {trait3}.",
        "Use the following rule for the {place}: if a person is {trait} and is also {trait2}, that person is {trait3}.",
    ),
    "r_if": (
        "Being {trait} guarantees that the same person is {trait2}.",
        "Each person described as {trait} qualifies as {trait2} as well.",
        "For any person, the description {trait2} follows from being {trait}.",
        "If the description {trait} applies to a person, so does {trait2}.",
        "Whenever the notes classify a person as {trait}, that person must also be {trait2}.",
    ),
    "r_fact": (
        "{who} has the trait {trait}.",
        "The trait {trait} applies to {who}.",
        "For {who}, the recorded trait is {trait}.",
        "The notes classify {who} as {trait}.",
        "The group counts {who} among the people who are {trait}.",
    ),
    "r_not": (
        "{who} lacks the trait {trait}.",
        "The trait {trait} is absent in {who}.",
        "The record explicitly denies that {who} is {trait}.",
        "The notes rule out the description {trait} for {who}.",
        "The group excludes {who} from the people who are {trait}.",
    ),
    "q_logic": (
        "Judge the claim that {who} is {trait}. Reply with true, false, or unknown.",
        "For the claim that {who} is {trait}, give just true, false, or unknown.",
        "Give one verdict on {who} being {trait}: true, false, or unknown.",
        "Classify the statement that {who} is {trait} as true, false, or unknown.",
        "Can the rules settle whether {who} is {trait}? Reply with true, false, or unknown.",
    ),
}


def normalized(text):
    return tuple(re.findall(r"\w+|[^\w\s]", text.casefold()))


def verify_inventory():
    former = json.loads((W72 / "WORDINGS.json").read_text())["templates"]
    successor = json.loads((HERE.parent / "w72-successor/data/WORDINGS.json").read_text())["forms"]
    for slot, options in FORMS.items():
        protected = {normalized(r["text"]) for r in former[slot]["taught"]}
        protected.update(normalized(r["text"]) for r in successor.get(f"train/{slot}", []))
        if any(normalized(value) in protected for value in options):
            raise ValueError(f"reused taught form in {slot}")
    for name, pin in PARENT_PINS.items():
        if sha(HERE / "data" / name) != pin:
            raise ValueError(f"changed #335 parent payload: {name}")


def model_counts(rules, facts, who, query):
    """Independent truth table over all assignments to each person's traits."""
    a = query
    traits = sorted({t for premise, result in rules for t in (*premise, result)}
                    | {trait for _, trait, _ in facts})
    counts = {}
    for person in {name for name, _, _ in facts}:
        relevant = [(trait, sign) for name, trait, sign in facts if name == person]
        truth, falsehood = 0, 0
        for values in product((False, True), repeat=len(traits)):
            assignment = dict(zip(traits, values, strict=True))
            if any(assignment[trait] != sign for trait, sign in relevant):
                continue
            if any(all(assignment[x] for x in premise) and not assignment[result]
                   for premise, result in rules):
                continue
            truth += assignment[a]
            falsehood += not assignment[a]
        counts[person] = {"true": truth, "false": falsehood}
    observed = counts[who]
    if not all(sum(v.values()) > 0 for v in counts.values()):
        raise ValueError("inconsistent quartet variant")
    count = 1
    for v in counts.values():
        count *= sum(v.values())
    answer = "unknown" if observed["true"] and observed["false"] else "true" if observed["true"] else "false"
    return answer, count, counts


def build(out):
    verify_inventory()
    rng = random.Random(9980)
    rows, keys, oracles = [], [], []
    for group, (depth, setting, form) in enumerate(product(range(1, 6), range(4), range(5))):
        anchor, other = PEOPLE[(setting + form + depth) % len(PEOPLE)]
        if (depth + form) % 2:
            anchor, other = other, anchor
        query, given, *remaining = rng.sample(SETS[setting], len(SETS[setting]))
        chain = remaining[:depth]
        filler_true, filler_false = remaining[-2:]
        rules = [((query, given), chain[0])]
        rules.extend(((a,), b) for a, b in zip(chain, chain[1:]))
        rule_statements = [("r_and", dict(trait=query, trait2=given, trait3=chain[0]))]
        rule_statements.extend(("r_if", dict(trait=a, trait2=b)) for a, b in zip(chain, chain[1:]))
        tail = list(range(1, depth + 4))
        rng.shuffle(tail)
        ordering = [0, *tail]
        world = f"w72-tollens-binding/{group:03d}"
        reference = None
        for support_here, denial_here in product((False, True), repeat=2):
            support = anchor if support_here else other
            denial = anchor if denial_here else other
            facts = [
                (support, given, True),
                (other if support_here else anchor, filler_true, True),
                (denial, chain[-1], False),
                (other if denial_here else anchor, filler_false, False),
            ]
            outcome, count, person_counts = model_counts(rules, facts, anchor, query)
            expected = "false" if support_here and denial_here else "unknown"
            if outcome != expected:
                raise ValueError(f"unexpected truth-table verdict at {world}")
            if depth == 1 and count != (28 if support_here == denial_here else 36):
                raise ValueError("unexpected base-case model count")
            listed = rule_statements + [("r_fact" if sign else "r_not", dict(who=who, trait=trait))
                                        for who, trait, sign in facts]
            statements = [listed[i] for i in ordering]
            texts = [sentence(FORMS[slot][form], {**attrs, "place": PLACES[setting]})
                     for slot, attrs in statements]
            question = ("q_logic", dict(who=anchor, trait=query))
            question_text = sentence(FORMS["q_logic"][form], question[1])
            templates = [[slot, 2000 + form, f"binding-held-{form}"] for slot, _ in (*statements, question)]
            record = materialize(world, world, "conjunctive-binding", statements, texts, question,
                                 question_text, templates, outcome,
                                 tuple(ordering.index(i) for i in range(depth)))
            lex = sorted(normalized(record["prompt"]))
            if reference is not None and lex != reference:
                raise ValueError("unmatched lexical multiset")
            reference = lex
            ident = record["id"]
            rows.append(dict(id=ident, prompt=record["prompt"]))
            keys.append(dict(id=ident, world_id=world, depth=depth, form=form,
                             support_here=support_here, denial_here=denial_here, answer=outcome))
            oracles.append(dict(record, person_models=person_counts, consistent_models=count,
                                support_name=support, denial_name=denial,
                                support_index=ordering.index(depth), denial_index=ordering.index(depth + 2)))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate held prompts")
    out.mkdir(exist_ok=True, parents=True)
    rng.shuffle(rows)
    files = {
        "held-input.jsonl.gz": write(out / "held-input.jsonl.gz", rows),
        "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys),
        "oracle-records.jsonl.gz": write(out / "oracle-records.jsonl.gz", oracles),
    }
    manifest = dict(license="CC0-1.0", source="Original held-only English worlds and five authored wording registers",
                    split="held", worlds=100, rows=len(rows), depths=[1, 2, 3, 4, 5],
                    class_counts=Counter(r["answer"] for r in keys), parent_pins=PARENT_PINS,
                    files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def score(keys, predictions):
    index = {row["id"]: row for row in keys}
    given = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in index or ident in given or not isinstance(answer, str):
            raise ValueError(f"invalid prediction {ident}")
        token = re.fullmatch(r"(true|false|unknown)\.?", answer.strip(), re.I)
        given[ident] = token[1].casefold() if token else None
    cells = defaultdict(Counter)
    grouped = defaultdict(list)
    for ident, row in index.items():
        expected = row["answer"]
        actual = given.get(ident)
        hit = actual == expected
        pattern = f"{int(row['support_here'])}{int(row['denial_here'])}"
        for label in ("all", expected, f"binding/{pattern}", f"depth/{row['depth']}"):
            cells[label].update(rows=1, correct=hit, missing=ident not in given)
        grouped[row["world_id"], row["depth"]].append(hit)
    quartets = defaultdict(Counter)
    for (_, depth), hits in grouped.items():
        if len(hits) != 4:
            raise ValueError("incomplete evaluation quartet")
        for label in ("all", f"depth/{depth}"):
            quartets[label].update(quartets=1, complete=all(hits))
    class_accuracy = {name: cells[name]["correct"] / cells[name]["rows"] for name in ("false", "unknown")}
    return dict(rows=cells, quartets=quartets, balanced_accuracy=sum(class_accuracy.values()) / 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "binding")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), indent=2, sort_keys=True))
