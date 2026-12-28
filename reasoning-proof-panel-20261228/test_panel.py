import gzip
import json
from pathlib import Path
import tempfile
import unittest

from build import ANSWERS, LANGUAGES, build, records
from oracle import audit, clausal_verdict
from score import read_rows, score


class ProofPanelTests(unittest.TestCase):
    def test_oracles_and_depth(self):
        self.assertEqual(audit([2], [((2,), 3), ((3,), -1)], 1, 2)[1], 1)
        self.assertEqual(audit([2], [((4,), 1), ((3,), -1)], 2, 4)[1], 2)
        self.assertEqual(clausal_verdict([2], [((2, 3), 1), ((2, -3), 1)]), 0)
        with self.assertRaisesRegex(ValueError, "oracle disagreement"):
            audit([2], [((2, 3), 1), ((2, -3), 1)], 2, 1)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            clausal_verdict([1, -1], [])
        with self.assertRaisesRegex(ValueError, "minimum proof depth"):
            audit([2], [((2,), 1), ((2,), 3), ((3,), 1)], 0, 2)

    def test_matched_variants(self):
        bundles = {}
        for row, prompt, _ in records("held", 1, 20261228):
            bundles.setdefault((row["group_id"], row["language"]), {})[row["case"], row["variant"]] = (row, prompt)
        self.assertEqual(len(bundles), 6 * 3 * 2)
        for (_, language), group in bundles.items():
            self.assertEqual({group[index, "base"][0]["answer"] for index in range(3)}, set(ANSWERS[language]))
            # Same context, same rule text, same question. Only one fact changes.
            base_lines = [group[index, "base"][1].splitlines() for index in range(3)]
            for variant in base_lines[1:]:
                self.assertEqual([i for i in range(4) if variant[i] != base_lines[0][i]], [1])
                baseline_facts = base_lines[0][1].split(". ")
                changed_facts = variant[1].split(". ")
                self.assertEqual(len(baseline_facts), len(changed_facts))
                self.assertEqual(sum(a != b for a, b in zip(baseline_facts, changed_facts)), 1)
            for case in range(3):
                row, prompt = group[case, "base"]
                counterfactual = group[case, "adjacency"][1].splitlines()
                self.assertEqual([i for i in range(4) if counterfactual[i] != prompt.splitlines()[i]], [2])
                for variant in ("adjacency", "rename", "layout"):
                    other_row, other_prompt = group[case, variant]
                    self.assertEqual(other_row["answer"], row["answer"])
                    self.assertNotEqual(other_prompt, prompt)

    def test_exports_and_score(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            for name in ("one", "two"):
                build(out / name, 1, 1, 20261228)
            for file in (out / "one").iterdir():
                self.assertEqual(file.read_bytes(), (out / "two" / file.name).read_bytes())
            inputs = read_rows(out / "one" / "held-input.jsonl.gz")
            keys = read_rows(out / "one" / "held-key.jsonl.gz")
            train = read_rows(out / "one" / "train.jsonl.gz")
            self.assertEqual(len(inputs), 6 * 3 * 2 * 3 * 4)
            self.assertEqual([row["id"] for row in inputs], [row["id"] for row in keys])
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))
            self.assertFalse({row["group_id"] for row in train} & {row["group_id"] for row in keys})
            manifest = json.loads((out / "one" / "MANIFEST.json").read_text())
            self.assertEqual(len(gzip.decompress((out / "one" / "train.jsonl.gz").read_bytes()).splitlines()),
                             manifest["files"]["train.jsonl.gz"]["rows"])
            perfect = [{"id": row["id"], "answer": "\n" + row["answer"] + ".\nExplanation."} for row in keys]
            self.assertEqual(score(keys, perfect)["rows"]["overall"]["right"], len(keys))
            majority = [{"id": row["id"], "answer": ANSWERS[row["language"]][2]} for row in keys]
            result = score(keys, majority)
            self.assertEqual(result["rows"]["overall"]["right"], len(keys) // 3)
            self.assertTrue(all(value["right"] == 0 for value in result["groups_by_language"].values()))
            self.assertEqual(score(keys, perfect[:-1])["missing"], 1)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score(keys, perfect + perfect[:1])


if __name__ == "__main__":
    unittest.main()
