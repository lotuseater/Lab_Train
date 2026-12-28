from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from paraphrases import build, frozen, OUT, score
from score import encode, read


def answers(keys):
    return [
        {
            "id": k["id"],
            "answer": encode((k["state"], k["amount"], k["support"]), k["language"]),
        }
        for k in keys
    ]


class ParaphraseTests(unittest.TestCase):
    def test_rebuild_and_fixed_context(self):
        source, _ = frozen()
        original = {row["id"]: row["prompt"].rsplit("\n", 1) for row in source}
        keys = {row["id"]: row for row in read(OUT / "key.jsonl.gz")}
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for path in OUT.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(tmp) / path.name).read_bytes()
                )
        for row in read(OUT / "input.jsonl.gz"):
            a, b = row["prompt"].rsplit("\n", 1)
            prefix, question = original[keys[row["id"]]["parent"]]
            self.assertEqual(a, prefix)
            self.assertNotEqual(b, question)

    def test_operation_collapse_with_refusals_held(self):
        _, original = frozen()
        derived = read(OUT / "key.jsonl.gz")
        gold = answers(derived)
        base = answers(original)
        self.assertEqual(
            score(derived, gold, base)["complete_original_and_paraphrased_worlds"], 18
        )
        single = {}
        for k, out in zip(derived, gold, strict=True):
            if k["operation"] == "one":
                single[
                    k["group_id"], k["language"], k["mode"], k["time"], k["form"]
                ] = out["answer"]
        for k, out in zip(derived, gold, strict=True):
            if k["operation"] == "sum":
                out["answer"] = single[
                    k["group_id"], k["language"], k["mode"], k["time"], k["form"]
                ]
        r = score(derived, gold, base)
        self.assertEqual(r["complete_original_and_paraphrased_worlds"], 0)
        self.assertEqual(r["pairs"]["desk/operation/known"]["both_correct"], 0)
        self.assertEqual(r["pairs"]["review/operation/refusal"]["both_correct"], 72)

    def test_missing_inventory(self):
        _, original = frozen()
        keys = read(OUT / "key.jsonl.gz")
        with self.assertRaisesRegex(ValueError, "inventories"):
            score(keys, answers(keys)[:-1], answers(original))


if __name__ == "__main__":
    unittest.main()
