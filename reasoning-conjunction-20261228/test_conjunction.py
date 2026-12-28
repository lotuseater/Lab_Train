from collections import Counter
from pathlib import Path
import tempfile
import unittest

from audit_text import audit, check
from build import build, clausal_verdict, groups, minimum_rounds, word_bag
from score import read_rows, score


class ConjunctionTests(unittest.TestCase):
    def test_binary_and_ternary_projection_is_not_a_proof(self):
        rules = [((4, 2, 3), 1), ((5, -2, -3), -1)]
        true, false, unknown = [4, 5, 2, 3], [4, 5, -2, -3], [4, 5, 2, -3]
        self.assertEqual([clausal_verdict(facts, rules) for facts in (true, false, unknown)], [0, 1, 2])
        projection = [((body[0],), head) for body, head in rules]
        self.assertTrue(all({1, -1} <= minimum_rounds(facts, projection).keys()
                            for facts in (true, false, unknown)))
        # Agreement on proof depth requires use of the independently derived
        # later antecedent. The primary fact has been known since round zero.
        parallel = [((2,), 8), ((3,), 9), ((4, 8, 9), 1)]
        self.assertEqual(minimum_rounds(true, parallel)[1][0], 2)
        self.assertEqual(clausal_verdict(unknown, parallel), 2)

    def test_train_held_and_matched_words(self):
        seen_families = {}
        for split, count in (("train", 4), ("held", 4)):
            families, slots = set(), Counter()
            for solved, rows in groups(split, count, 2026122802):
                self.assertEqual([item["unary"] for item in solved], [(1, -1)] * 3)
                seen = {}
                for key, prompt, response in rows:
                    families.add(key["family"])
                    self.assertEqual(key["proof_depth"], None if key["label"] == "unknown" else key["design_depth"])
                    self.assertEqual(response.splitlines()[0], key["answer"])
                    bucket = key["language"], key["variant"]
                    self.assertEqual(seen.setdefault(bucket, word_bag(prompt)), word_bag(prompt))
                for item in solved:
                    if "changed_slot" in item:
                        slots[item["changed_slot"]] += 1
            self.assertEqual(set(slots), {2, 3})
            seen_families[split] = families
        self.assertTrue(seen_families["train"].isdisjoint(seen_families["held"]))

    def test_exports_and_baseline_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("one", "two"):
                build(root / name, 2026122802, 1, 1)
            for file in (root / "one").iterdir():
                self.assertEqual(file.read_bytes(), (root / "two" / file.name).read_bytes())
            rendered = audit(root / "one")
            self.assertEqual(rendered["train"]["proof_depth_match"], 108)
            self.assertEqual(rendered["held"]["proof_depth_match"], 324)
            keys = list(read_rows(root / "one" / "held-key.jsonl.gz"))
            inputs = list(read_rows(root / "one" / "held-input.jsonl.gz"))
            self.assertEqual(len(keys), 324)
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))
            self.assertEqual([row["id"] for row in inputs], [row["id"] for row in keys])
            true_index = next(i for i, item in enumerate(keys) if item["language"] == "en" and item["label"] == "true")
            target = inputs[true_index]["prompt"].replace("Each test fails when its arithmetic condition fails.", "")
            with self.assertRaisesRegex(ValueError, "missing signed arithmetic semantics"):
                check(target, "en", "True")
            with self.assertRaisesRegex(ValueError, "answer disagree"):
                check(inputs[true_index]["prompt"], "en", "False")
            found = [{"id": row["id"], "answer": row["answer"] + "."} for row in keys]
            exact = score(keys, found)
            self.assertEqual(exact["rows"]["overall"]["right"], 324)
            self.assertEqual(exact["all_variants_and_languages_correct"], 18)
            unary = [{"id": row["id"], "answer": "Unknown" if row["language"] == "en" else "Невідомо"} for row in keys]
            shortcut = score(keys, unary)
            self.assertEqual(shortcut["rows"]["overall"]["right"], 108)
            self.assertEqual(shortcut["all_variants_and_languages_correct"], 0)
            self.assertTrue(all(bucket["both_right"] == 0 for bucket in shortcut["pairs"].values()))
            self.assertEqual(score(keys, found[:-1])["rows"]["overall"]["missing"], 1)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score(keys, found + found[:1])


if __name__ == "__main__":
    unittest.main()
