from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, logic
from score import certificate, example, read, score


DATA = Path(__file__).parent / "data"


class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.keys = read(DATA / "dev-key.jsonl.gz")

    def test_release_is_byte_identical(self):
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for file in DATA.iterdir():
                self.assertEqual(file.read_bytes(), (Path(tmp) / file.name).read_bytes())

    def test_all_reference_certificates_and_pairs(self):
        predictions = [{"id": key["id"], "answer": example(key)} for key in self.keys]
        scores = score(self.keys, predictions)
        self.assertEqual(scores["complete_worlds"], 48)
        for result in scores["pairs"].values():
            self.assertEqual(result, {"pairs": 768, "complete": 768})
        self.assertEqual(score(self.keys, predictions[1:])["complete_worlds"], 47)

    def test_unknown_requires_all_exits(self):
        key = next(k for k in self.keys if k["verdict"] == "unknown")
        good = example(key).splitlines()[1]
        self.assertTrue(certificate(good, key))
        self.assertFalse(certificate(good.split(",")[0], key))
        self.assertFalse(certificate(good + ", " + good.split(",")[0], key))

    def test_accepts_alternative_valid_derivations(self):
        key = next(k for k in self.keys if k["family"] == "alternative-proof" and k["verdict"] == "true")
        original = key["rules"]
        for rule in key["reference_proof"]:
            # Keep ordinals but block the removed producer with an unreachable premise.
            rules = [(["ZZ9"], target) if j == rule else (p, target)
                     for j, (p, target) in enumerate(original, 1)]
            _, used = logic.closure(key["facts"], rules)
            proof = logic.proof_order(key["query"], used, rules)
            if proof:
                self.assertNotEqual(list(proof), key["reference_proof"])
                self.assertTrue(certificate(", ".join(map(str, proof)), key))
                return
        self.fail("no independently valid alternative derivation")


if __name__ == "__main__":
    unittest.main()
