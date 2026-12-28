from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, parse_prompt, response
from score import read, score, shortcuts

DATA = Path(__file__).parent / "data"


class GapTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for path in DATA.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(tmp) / path.name).read_bytes()
                )

    def test_no_equal_timestamps_and_query_only_cutoffs(self):
        keys = {r["id"]: r for r in read(DATA / "held-key.jsonl.gz")}
        pairs = defaultdict(dict)
        for row in read(DATA / "held-input.jsonl.gz"):
            k = keys[row["id"]]
            entries, cut, required = parse_prompt(row["prompt"], "held", k["language"])
            self.assertNotIn(cut, {issue for _, issue, _, _ in entries})
            self.assertEqual(len(required), 2 if k["scope"] == "both" else 1)
            for ident, support in zip(required, k["support"], strict=True):
                if support is not None:
                    record, issue = support.split("@")
                    self.assertEqual(record, ident)
                    self.assertLess(int(issue), cut)
            cell = pairs[k["group_id"], k["language"], k["swap"], k["mode"], k["scope"]]
            cell[k["time"]] = row["prompt"].rsplit("\n", 1)[0]
        for cell in pairs.values():
            self.assertEqual(len(set(cell.values())), 1)
            self.assertEqual(set(cell), {0, 1, 2})

    def test_oracle_and_temporal_failures(self):
        keys = read(DATA / "held-key.jsonl.gz")
        oracle = [
            {
                "id": k["id"],
                "answer": response(
                    (k["states"], k["amounts"], k["total"], k["support"]), k["language"]
                ),
            }
            for k in keys
        ]
        result = score(keys, oracle)
        self.assertEqual(result["rows"]["all"]["complete"], 1296)
        self.assertEqual(result["complete_worlds"], 12)
        audit = shortcuts(keys, read(DATA / "held-input.jsonl.gz"))
        self.assertEqual(audit["mixed_cutoff"]["rows"]["all"]["future_support"], 216)
        self.assertTrue(all(row["complete_worlds"] == 0 for row in audit.values()))


if __name__ == "__main__":
    unittest.main()
