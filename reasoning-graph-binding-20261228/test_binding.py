import json
from pathlib import Path
import tempfile
import unittest

from audit_text import audit, parse
from build import build, cases, clausal_verdict, feature_vectors
from score import read, score


class BindingTests(unittest.TestCase):
    def test_graph_differs_with_same_numbers_and_feature_bag(self):
        for held in (False, True):
            pairs = {}
            for key, prompt, evidence, _ in cases("example", 5, "museum", held, 9):
                if key["language"] != "en" or key["variant"] != "base" or key["cell"][:2] != [0, 0]:
                    continue
                facts, rules, reparsed_evidence = parse(prompt, "en")
                self.assertEqual(reparsed_evidence, evidence)
                pairs[tuple(key["cell"][2:])] = (clausal_verdict(facts, rules), feature_vectors(prompt, evidence))
            original, features = pairs[0, 0, 0]
            self.assertEqual(original, 0)
            for change, expected in (((1, 0, 0), 2), ((0, 1, 0), 2), ((0, 0, 1), 1)):
                self.assertEqual(pairs[change], (expected, features))

    def test_exports_and_parser(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ("one", "two"):
                build(root / path, 2026122804, 1, 1)
            for item in (root / "one").iterdir():
                self.assertEqual(item.read_bytes(), (root / "two" / item.name).read_bytes())
            path = root / "one"
            manifest = json.loads((path / "MANIFEST.json").read_text())
            text_audit = audit(path)
            for split in ("train", "held"):
                self.assertEqual(manifest["audits"][split]["shortcut_ceilings"],
                                 text_audit[split]["shortcut_ceilings"])
            inputs = list(read(path / "held-input.jsonl.gz"))
            keys = list(read(path / "held-key.jsonl.gz"))
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))
            self.assertEqual([row["id"] for row in keys], [row["id"] for row in inputs])
            predictions = [{"id": row["id"], "answer": row["answer"] + "."} for row in keys]
            exact = score(keys, predictions)
            self.assertEqual(exact["rows"]["overall"]["right"], len(keys))
            self.assertEqual(exact["complete_worlds"], 15)
            for value in exact["matched_pairs"].values():
                self.assertEqual(value["pairs"], value["both_right"])
            shortcut = [{"id": row["id"], "answer": "Unknown" if row["language"] == "en" else "Невідомо"}
                        for row in keys]
            partial = score(keys, shortcut)
            self.assertEqual(partial["rows"]["overall"]["right"], len(keys) // 2)
            self.assertEqual(partial["complete_worlds"], 0)
            self.assertEqual(score(keys, predictions[:-1])["rows"]["overall"]["missing"], 1)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score(keys, predictions + predictions[:1])


if __name__ == "__main__":
    unittest.main()
