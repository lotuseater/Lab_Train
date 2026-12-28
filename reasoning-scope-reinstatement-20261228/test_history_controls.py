from collections import defaultdict
import unittest

from build import read_facts
from history_controls import OUT, score
from score import encode, read
from text_controls import recode


class HistoryControlsTest(unittest.TestCase):
    def test_old_history_is_below_cutoff_and_sign_twins_match(self):
        keys = {k["id"]: k for k in read(OUT / "key.jsonl.gz")}
        cells = defaultdict(dict)
        for row in read(OUT / "input.jsonl.gz"):
            k = keys[row["id"]]
            _, notices, cut, _ = read_facts(
                recode(row["prompt"], k["language"]), "held", k["language"]
            )
            old = [line for line in notices if len(line[2]) > 3]
            self.assertEqual(len(old), 2 * k["history_per_id"])
            self.assertTrue(all(line[1] < cut for line in old))
            self.assertTrue(all(line[3] == (k["policy"] == "include") for line in old))
            cells[k["parent"], k["history_per_id"], k["placement"]][k["policy"]] = k[
                "chat_tokens"
            ]
        for cell in cells.values():
            self.assertEqual(len(set(cell.values())), 1)

    def test_history_loss_and_old_citations(self):
        keys = read(OUT / "key.jsonl.gz")
        answers = [
            {"id": k["id"], "answer": encode(k["included"], k["total"], k["support"])}
            for k in keys
        ]
        self.assertEqual(score(keys, answers)["complete_worlds"], 12)
        for k, row in zip(keys, answers, strict=True):
            if k["history_per_id"] == 128 and k["policy"] == "exclude":
                row["answer"] = encode(k["included"], k["total"], ["D1002", "D1003"])
        result = score(keys, answers)
        for position in ("before", "after"):
            self.assertEqual(
                result["baseline_pairs"][f"128/{position}/exclude"]["lost"], 48
            )
        self.assertEqual(result["rows"]["all"]["older_citation"], 96)
        self.assertEqual(result["complete_worlds"], 0)


if __name__ == "__main__":
    unittest.main()
