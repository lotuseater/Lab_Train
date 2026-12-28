from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import ARMS, HERE, build, worlds
from score import score


class ProofSupportTest(unittest.TestCase):
    def test_determinism_and_matched_arms(self):
        groups = defaultdict(dict)
        for prompt, key, _ in worlds():
            groups[key["world_id"], key["language"]][key["arm"]] = (
                prompt["prompt"],
                key,
            )
        self.assertEqual(len(groups), 240)
        for arms in groups.values():
            self.assertEqual(set(arms), set(ARMS))
            self.assertEqual(len({key["answer"] for _, key in arms.values()}), 1)
            counts = {name: key["statement_count"] for name, (_, key) in arms.items()}
            self.assertEqual(counts["plus4"] - counts["proof_only"], 4)
            self.assertEqual(counts["plus8"] - counts["proof_only"], 8)
            self.assertEqual(counts["alternate"], counts["plus8"])
            self.assertEqual(
                len(
                    set(arms["plus8"][0].splitlines())
                    - set(arms["alternate"][0].splitlines())
                ),
                2,
            )
            n = len(arms["proof_only"][1]["minimal_supports"])
            self.assertEqual(len(arms["alternate"][1]["minimal_supports"]), 2 * n)
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for expected in (HERE / "data").iterdir():
                self.assertEqual(
                    expected.read_bytes(), (out / expected.name).read_bytes()
                )

    def test_score_separates_any_and_all_supports(self):
        keys = {key["id"]: key for _, key, _ in worlds()}
        predictions = {
            ident: {
                "answer": key["answer"],
                "supports": [list(indices) for indices in key["minimal_supports"][:1]],
            }
            for ident, key in keys.items()
        }
        result = score(keys, predictions)
        self.assertEqual(result["complete_worlds"], 120)
        self.assertEqual(result["pairs"]["plus8/alternate"]["both_correct"], 240)
        self.assertEqual(result["rows"]["alternate"]["supports_any_minimal_exact"], 160)
        self.assertEqual(result["rows"]["alternate"]["supports_all_exact"], 80)
        self.assertEqual(
            Counter(k["verdict"] for k in keys.values()),
            {"true": 320, "false": 320, "unknown": 320},
        )
