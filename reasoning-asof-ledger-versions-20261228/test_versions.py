from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import controls, encode, read, score

DATA = Path(__file__).parent / "data"


class VersionTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as scratch:
            build(Path(scratch))
            for path in DATA.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(scratch) / path.name).read_bytes()
                )

    def test_cutoff_twins_and_status(self):
        keys = {row["id"]: row for row in read(DATA / "held-key.jsonl.gz")}
        pairs = defaultdict(dict)
        for row in read(DATA / "held-input.jsonl.gz"):
            key = keys[row["id"]]
            pair = pairs[
                key["group_id"], key["language"], key["mode"], key["operation"]
            ]
            pair[key["time"]] = row["prompt"].rsplit("\n", 1)
            self.assertEqual(
                key["state"],
                (
                    "known"
                    if key["time"] == "early" or key["mode"] == "correction"
                    else ("conflict" if key["mode"] == "conflict" else "withdrawn")
                ),
            )
        self.assertEqual(len(pairs), 216)
        for pair in pairs.values():
            self.assertEqual(pair["early"][0], pair["late"][0])
            self.assertNotEqual(pair["early"][1], pair["late"][1])

    def test_oracle_provenance_and_cutoff_shortcuts(self):
        keys = read(DATA / "held-key.jsonl.gz")
        predictions = [
            {
                "id": k["id"],
                "answer": encode(
                    (k["state"], k["amount"], k["support"]), k["language"]
                ),
            }
            for k in keys
        ]
        self.assertEqual(score(keys, predictions)["complete_worlds"], 18)
        predictions[0]["answer"] = (
            predictions[0]["answer"].rsplit("\n", 1)[0] + "\nR99@99"
        )
        self.assertEqual(score(keys, predictions)["rows"]["all"]["complete"], 431)
        baselines = controls(keys, read(DATA / "held-input.jsonl.gz"))
        for result in baselines.values():
            self.assertEqual(result["rows"]["all"]["complete"], 216)
            self.assertEqual(result["cutoff_pairs"]["all"]["both_correct"], 0)
            self.assertEqual(result["complete_worlds"], 0)


if __name__ == "__main__":
    unittest.main()
