from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from binding import model_counts, normalized
from binding_uk import TRAITS, build, score_uk
from build import HERE, read, sha


class UkrainianBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = HERE / "binding-uk"
        cls.keys = list(read(cls.folder / "held-key.jsonl.gz"))
        cls.records = list(read(cls.folder / "oracle-records.jsonl.gz"))

    def test_parallel_grounding_and_independent_truth_tables(self):
        english = {r["id"]: r for r in read(HERE / "binding/oracle-records.jsonl.gz")}
        self.assertEqual(set(english), {r["source_id"] for r in self.records})
        reverse = {uk: en for en, uk in TRAITS.items()}
        self.assertEqual(len(reverse), len(TRAITS))
        worlds = defaultdict(list)
        for row in self.records:
            source = english[row["source_id"]]
            prompt = row["prompt"].encode()
            cuts = [0] + [n + 1 for n in row["statement_ends"]] + [row["question_end"] + 1]
            slots = row["statements"] + [row["question"]]
            rules, facts = [], []
            for index, ((slot, attrs), (old_slot, old_attrs)) in enumerate(
                zip(slots, source["statements"] + [source["question"]], strict=True)
            ):
                self.assertEqual(slot, old_slot)
                bounds = prompt[cuts[index]:cuts[index+1] - 1].decode()
                for attr, value in attrs.items():
                    self.assertIn(f"«{value}»", bounds)
                    self.assertEqual(reverse[value] if attr.startswith("trait") else value, old_attrs[attr])
                if slot == "r_and":
                    rules.append(((attrs["trait"], attrs["trait2"]), attrs["trait3"]))
                elif slot == "r_if":
                    rules.append(((attrs["trait"],), attrs["trait2"]))
                elif slot in {"r_not", "r_fact"}:
                    facts.append((attrs["who"], attrs["trait"], slot == "r_fact"))
            question = row["question"][1]
            self.assertEqual(model_counts(rules, facts, question["who"], question["trait"]),
                             (source["answer"], source["consistent_models"], source["person_models"]))
            self.assertEqual(row["witness_rules"], source["witness_rules"])
            worlds[row["world_id"]].append(sorted(normalized(row["prompt"])))
        self.assertEqual(len(worlds), 100)
        self.assertTrue(all(len(v) == 4 and all(x == v[0] for x in v) for v in worlds.values()))

    def test_raw_localized_scoring_and_shortcut(self):
        predictions = [{"id": r["id"], "answer": "Хиба." if r["answer"] == "false" else "Невідомо."}
                       for r in self.keys]
        passed = score_uk(self.keys, predictions)
        self.assertEqual(passed["balanced_accuracy"], 1)
        self.assertEqual(passed["quartets"]["all"]["complete"], 100)
        self.assertEqual([passed["quartets"][f"depth/{d}"]["complete"] for d in range(1, 6)], [20] * 5)
        shortcut = score_uk(self.keys, [dict(row, answer="невідомо") for row in predictions])
        self.assertEqual(shortcut["rows"]["all"]["correct"], 300)
        self.assertEqual(shortcut["balanced_accuracy"], 0.5)
        self.assertEqual(shortcut["quartets"]["all"]["complete"], 0)
        predictions[0]["answer"] = "невідомо. Є пояснення."
        self.assertEqual(score_uk(self.keys, predictions)["quartets"]["all"]["complete"], 99)

    def test_byte_rebuild(self):
        with TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for path in out.iterdir():
                self.assertEqual(sha(path), sha(self.folder / path.name))
