from itertools import product
import json
from pathlib import Path
import random
import tempfile
import unittest

from certify_rules import HERE, build, certified, load


def truth_table(statements, query):
    labels = set()
    for bits in product((False, True), repeat=5):
        world = dict(zip("abcde", bits, strict=True))
        valid = True
        for slot, attrs in statements:
            first, second = world[attrs["trait"]], world[attrs.get("trait2", attrs["trait"])]
            if slot in {"r_fact", "r_not"}:
                valid &= first == (slot == "r_fact")
            elif slot == "r_and":
                valid &= not (first and second) or world[attrs["trait3"]]
            else:
                valid &= not first or (second == (slot == "r_if"))
        if valid:
            labels.add(world[query])
    return {frozenset(): "inconsistent", frozenset({True}): "true",
            frozenset({False}): "false", frozenset({True, False}): "unknown"}[frozenset(labels)]


class CertifiedRuleTest(unittest.TestCase):
    def test_single_rule_deletion_matches_truth_table(self):
        module = load("w72-tollens")
        rng = random.Random(10446)
        for _ in range(200):
            facts = [("r_fact" if rng.randrange(2) else "r_not", dict(who="Ada", trait=x))
                     for x in rng.sample("abcde", rng.randrange(1, 4))]
            rules = []
            for _ in range(rng.randrange(1, 8)):
                slot = rng.choice(["r_if", "r_ifnot", "r_and"])
                p, q, conclusion = rng.sample("abcde", 3)
                attrs = dict(trait=p, trait2=q, trait3=conclusion) if slot == "r_and" else dict(trait=p, trait2=q)
                rules.append((slot, attrs))
            statements = facts + rules
            goal = rng.choice("abcde")
            gold = truth_table(statements, goal)
            row = dict(statements=statements, question=("q_logic", dict(who="Ada", trait=goal)), answer=gold)
            exact, indices = certified(module, row)
            self.assertEqual(exact, gold)
            if gold in {"true", "false"}:
                check = [i for i in range(len(facts), len(statements))
                         if truth_table(statements[:i] + statements[i+1:], goal) != gold]
                self.assertEqual(indices, check)
            else:
                self.assertIsNone(indices)

    def test_rebuild_and_holdout_pair_balance(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes(), path.name)
        audit = json.loads((HERE / "data/CERTIFIED-RULES.json").read_text())
        self.assertEqual(sum(s["aligned"]["rows"] for s in audit["sources"].values()), 32362)
        self.assertEqual(sum(audit["held_path_pairs_by_mandatory_rules"].values()), 97)
        deep = audit["sources"]["deep/confirmation"]
        self.assertEqual(deep["aligned"]["certified"], 400)
        self.assertAlmostEqual(deep["stated_depth"]["4"]["mean_mandatory"], 2.51)
        self.assertAlmostEqual(deep["stated_depth"]["5"]["mean_mandatory"], 2.805)
        for cell, counts in deep["paired_bins"].items():
            settled = cell.split("/")[1].split("-")[0]
            self.assertEqual(counts["unknown"], counts[settled])
            self.assertEqual(counts["unique_worlds"], counts["pairs"])
