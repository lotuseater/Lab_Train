from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import encode, read, score, shortcut_audit

DATA = Path(__file__).parent / "data"


class SlotTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as scratch:
            out = Path(scratch)
            build(out)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (out / path.name).read_bytes())

    def test_query_only_pairs_and_balance(self):
        rows = read(DATA / "held-input.jsonl.gz")
        keys = {row["id"]: row for row in read(DATA / "held-key.jsonl.gz")}
        pairs = defaultdict(dict)
        balance = defaultdict(Counter)
        for row in rows:
            key = keys[row["id"]]
            balance[key["slot"]][key["status"]] += 1
            group = (
                key["group_id"],
                key["language"],
                key["role"],
                key["link_withdrawn"],
                key["withdrawn_slot"],
            )
            pairs[group][key["slot"]] = row["prompt"]
        self.assertEqual(len(pairs), 576)
        self.assertEqual(balance[1], balance[2])
        for pair in pairs.values():
            prefix, query = pair[1].rsplit("\n", 1)
            self.assertEqual(pair[2], prefix + "\n" + query.replace("1", "2"))

    def test_oracle_and_shortcuts(self):
        keys = read(DATA / "held-key.jsonl.gz")
        predictions = [
            {
                "id": k["id"],
                "answer": encode(
                    (k["status"], k["amount"], k["support"]), k["language"]
                ),
            }
            for k in keys
        ]
        self.assertEqual(score(keys, predictions)["complete_worlds"], 12)
        audit = shortcut_audit(read(DATA / "held-input.jsonl.gz"), keys)
        self.assertEqual(len(audit), 7)
        self.assertTrue(all(arm["complete_worlds"] == 0 for arm in audit.values()))
        self.assertEqual(
            audit["slot"]["changed_pairs"]["slot/changed"]["both_complete"], 0
        )


if __name__ == "__main__":
    unittest.main()
