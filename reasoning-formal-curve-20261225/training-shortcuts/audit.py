"""Audit shallow training shortcuts and export controlled groups by proof depth."""

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from fractions import Fraction
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PINS = {
    "w72-tollens": "4a41635a5fe7d6ee322ea6baf9ff50075a972f3226c7ff2e20ce9a4ed5d5c48f",
    "w72-chance-evidence": "dc787058e29d802d99e9a3d8e8a0125eef272ee694afaaf53cb4657dfa255170",
}


def load(name):
    spec = spec_from_file_location(name, ROOT / name / "build.py")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def pinned_train(module):
    path = module.HERE / "data/train.jsonl.gz"
    if module.sha(path) != PINS[module.HERE.name]:
        raise ValueError(f"changed train input: {path}")
    return module.read(path)


def least_rules(module, row):
    who, trait = (row["question"][1][k] for k in ("who", "trait"))
    facts, rules = [], []
    for item in row["statements"]:
        (facts if item[0] in {"r_fact", "r_not"} else rules).append(item)
    for k in range(row["depth"] + 1):
        for subset in combinations(rules, k):
            if not module.models(module.to_cnf((*facts, *subset), who), [(trait, True)]):
                return k
    raise ValueError(f"witness does not entail denial: {row['id']}")


def logic_control(module, row, form):
    """Insert one dead rule, then exchange its head with the witness terminal."""
    statements = row["statements"]
    existing = {cell for _, fields in statements for cell in fields.values()}
    left, right = ("versatile", "reflective")
    if {left, right} & existing:
        return None
    index = row["witness_rules"][-1]
    _, last = statements[index]
    terminal = last["trait2"]
    who, trait = (row["question"][1][k] for k in ("who", "trait"))
    text = module.base_sentences(row)
    meta = row["wording"]["templates"]
    old_rule = dict(last)
    new_rule = dict(last, trait2=right)
    questions = row["prompt"].splitlines()[1]
    pairs = []
    name = row["group_id"] + "/path-control"
    for family, answer, witness, dead in (
        ("intact", "false", old_rule, dict(trait=left, trait2=right)),
        ("broken", "unknown", new_rule, dict(trait=left, trait2=terminal)),
    ):
        records = list(statements)
        records[index] = ("r_if", witness)
        records.insert(-1, ("r_if", dead))
        phrases = text[:]
        phrases[index] = module.sentence(form["text"], witness)
        phrases.insert(-1, module.sentence(form["text"], dead))
        if module.verdict(records, who, trait) != answer:
            return None
        templates = [*meta[:index], ["r_if", form["index"], form["axis"]], *meta[index+1:-2],
                     ["r_if", form["index"], form["axis"]], *meta[-2:]]
        pair = module.materialize(row["world_id"], name, family, records, phrases,
                                  row["question"], questions, templates, answer, row["witness_rules"])
        pair["source_id"] = row["id"]
        pairs.append(pair)
    token = lambda s: sorted(re.findall(r"\w+|[^\w\s]", s))
    if token(pairs[0]["prompt"]) != token(pairs[1]["prompt"]):
        raise ValueError(f"unmatched path twin: {row['id']}")
    return pairs


def audit_logic(module):
    out = defaultdict(Counter)
    clean = defaultdict(list)
    forms = json.loads((module.W72 / "WORDINGS.json").read_text())["templates"]["r_if"]["taught"]
    paired_ids = set()
    for i, row in enumerate(pinned_train(module)):
        depth = row["depth"]
        denial = row["family"] == "denied"
        # Entailment after removing rules is monotone on this consistent bank.
        # Dropping rules from an unknown row preserves the two countermodels.
        minimum = least_rules(module, row) if denial else None
        for cell in ("all", str(depth), f"{depth}/{row['family']}"):
            out[cell].update(rows=1, sign_only=1, one_rule_correct=(minimum is None or minimum <= 1))
            if denial:
                out[cell].update(denied=1, one_rule_denial=minimum <= 1, shorter_than_witness=minimum < depth)
        if denial and minimum == depth:
            twins = logic_control(module, row, forms[i % len(forms)])
            if twins and not {r["id"] for r in twins} & paired_ids:
                paired_ids.update(r["id"] for r in twins)
                clean[depth].extend(twins)
    return out, clean


def chance_shortcuts(module, chain, sign, family):
    bit = Fraction(sign)
    backward = family != "causal"
    exact = module.backward(chain, sign) if backward else module.forward(chain, sign)
    prior = chain.prior if backward else module.marginal(chain, chain.prior)
    values = {"no_observation": prior, "observed_state_only": bit,
              "forward_only": module.marginal(chain, bit if backward else chain.prior)}
    shallow = {"observed_state_only"}
    if backward:
        shallow.add("no_observation")
    for n in range(1, chain.depth):
        for anchor, edges in (("prefix", chain.rules[:n]), ("suffix", chain.rules[-n:])):
            short = replace(chain, rules=edges)
            label = f"{anchor}_{n}"
            values[label] = module.backward(short, sign) if backward else module.forward(short, sign)
            shallow.add(label)
    return exact, values, shallow


def audit_chance(module):
    chains = {chain.identity: chain for chain in module.chains("train")}
    counts, groups = defaultdict(Counter), defaultdict(list)
    for row in pinned_train(module):
        family, depth = row["family"], row["depth"]
        graph = [chains[identity] for identity in row["source_worlds"]]
        query = row["question"][1]["x"]
        asked = next(i for i, chain in enumerate(graph) if query in chain.nodes)
        clue = row["state_polarities"][asked]
        exact, predictions, shallow = chance_shortcuts(module, graph[asked], clue, family)
        if exact != Fraction(row["exact"]):
            raise ValueError(f"transitions disagree with pinned answer: {row['id']}")
        if len(graph) == 2:
            predictions["other_root_observation"] = module.backward(graph[asked], row["state_polarities"][1 - asked])
            predictions["only_relevant_branch"] = exact
        hits = {label: value is not None and module.rounded(value) == module.rounded(exact)
                for label, value in predictions.items()}
        fewer_rules = any(hits[label] for label in shallow)
        admitted = fewer_rules or hits["no_observation"] or hits["forward_only"]
        for cell in ("all", family, f"{family}/{depth}"):
            counts[cell].update(rows=1, any_fewer_rules=fewer_rules, any_screened=admitted, **hits)
        if family != "independent-roots":
            groups[family, depth, row["group_id"]].append((row, admitted))
    clean = defaultdict(list)
    for (family, depth, _), twins in groups.items():
        if len(twins) != 2:
            raise ValueError("incomplete source observation twins")
        if not any(admitted for _, admitted in twins):
            clean[family, depth].extend(row for row, _ in twins)
    return counts, clean


def build(out):
    logic = load("w72-tollens")
    chance = load("w72-chance-evidence")
    logic_stats, logic_clean = audit_logic(logic)
    chance_stats, chance_clean = audit_chance(chance)
    out.mkdir(exist_ok=True, parents=True)
    files = {}
    for depth, rows in sorted(logic_clean.items()):
        name = f"logic-depth-{depth}.jsonl.gz"
        files[name] = logic.write(out / name, rows)
    for (family, depth), rows in sorted(chance_clean.items()):
        name = f"chance-{family}-depth-{depth}.jsonl.gz"
        files[name] = chance.write(out / name, rows)
    receipt = dict(train_pins=PINS, logic=logic_stats, chance=chance_stats, files=files)
    (out / "AUDIT.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    args = parser.parse_args()
    build(args.out)
