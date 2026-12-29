from collections import Counter, defaultdict
from pathlib import Path
import re
import tempfile
import unittest

from panel import HERE, LABELS, read, signature
from prose_transfer import build, score_transfer


class ProseTransferTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(HERE / "transfer/held-key.jsonl.gz")
        cls.inputs = {r["id"]: r["prompt"] for r in read(HERE / "transfer/held-input.jsonl.gz")}

    def test_exact_rebuild(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "transfer" / file.name).read_bytes(), file.name)

    def test_disjoint_signatures_and_balanced_pairing(self):
        old = read(HERE / "data/held-key.jsonl.gz")
        self.assertFalse({signature(10, r["priors"][1], r["table"]) for r in old}
                         & {signature(10, r["priors"][1], r["table"]) for r in self.keys})
        pairs, swapped = defaultdict(list), defaultdict(list)
        for row in self.keys:
            pairs[row["pair_id"]].append(row)
            swapped[row["world_id"], row["effect"], row["language"], row["surface"]].append(row)
        self.assertEqual(len(pairs), 288)
        for table, prose in pairs.values():
            self.assertNotEqual(table["surface"], prose["surface"])
            self.assertEqual(table["probabilities"], prose["probabilities"])
            self.assertEqual(table["direction"], prose["direction"])
        for a, b in swapped.values():
            split = lambda text: sorted(re.findall(r"\w+|[^\w\s]", text))
            self.assertEqual(split(self.inputs[a["id"]]), split(self.inputs[b["id"]]))
        self.assertEqual(Counter((r["surface"], r["direction"]) for r in self.keys),
                         {(surface, direction): 96 for surface in ("prose", "table") for direction in range(3)})

    def test_paired_outcomes_from_raw_replies(self):
        answers = [dict(id=r["id"], answer="\n".join((*r["probabilities"], LABELS[r["language"]][r["direction"]])))
                   for r in self.keys]
        result = score_transfer(self.keys, answers)
        self.assertEqual(result["paired"]["all"]["both"], 288)
        for surface in ("prose", "table"):
            self.assertEqual(result["by_surface"][surface]["worlds"]["complete"], 36)
        prose_id = next(r["id"] for r in self.keys if r["surface"] == "prose")
        missing = score_transfer(self.keys, [r for r in answers if r["id"] != prose_id])
        self.assertEqual(missing["paired"]["all"]["table_only"], 1)
        self.assertEqual(missing["by_surface"]["prose"]["fields"]["all"]["missing"], 1)
