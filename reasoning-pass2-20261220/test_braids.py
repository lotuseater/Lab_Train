"""Independent truth-set checks for the deletions and the local classifier."""
from collections import Counter
from functools import lru_cache
import gzip
import json
from pathlib import Path
import unittest

import braids


@lru_cache(None)
def column(index):
    # Bit k represents that variable's value in assignment k (A..K).
    return sum(1 << k for k in range(2048) if (k >> (ord(index)-65)) & 1)


def possible(root, start, edges, deleted):
    valid = column(root) if start else ((1 << 2048)-1) ^ column(root)
    for (u, v), parity in edges.items():
        if (u, v) != deleted:
            different = column(u) ^ column(v)
            valid &= different if parity else ~different
    return valid


class TestBraids(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = Path(__file__).resolve().parents[1] / "reasoning-checked-20261220" / "data"
        cls.rows = []
        for side in (braids.TRAIN, braids.DEV):
            with gzip.open(base / (side + ".jsonl.gz")) as data:
                cls.rows.extend(json.loads(line) for line in data)

    def test_split_and_complete_groups(self):
        drops, stats = braids.audit(iter(self.rows))
        self.assertEqual((stats["shared_signed_pairs"], stats["shared_with_cut"]), (22, 44))
        self.assertEqual((stats["shared_up_to_inversion"], stats["shared_with_cut_up_to_inversion"]),
                         (40, 80))
        self.assertEqual((stats["dropped_train_groups"], stats["dropped_train_rows"]), (22, 176))
        self.assertEqual(len(drops), 22)
        removed = [r for r in self.rows if r["group_id"] in drops]
        self.assertEqual({r["split"] for r in removed}, {braids.TRAIN})
        self.assertEqual(set(Counter(r["group_id"] for r in removed).values()), {8})
        for side in (braids.TRAIN, braids.DEV):
            self.assertEqual(stats[side]["matching_rows"], 88)
            self.assertEqual(stats[side]["matching_rows_up_to_inversion"], 176)
        remaining, after = braids.audit(r for r in self.rows if r["group_id"] not in drops)
        self.assertEqual(remaining, set())
        self.assertEqual(after["shared_up_to_inversion"], 0)
        self.assertEqual(after[braids.TRAIN]["rows"], 976)
        self.assertEqual(after[braids.DEV]["rows"], 384)

    def test_every_triangle_before_and_after(self):
        public = [r for r in self.rows if r["family"] == "braided-loops"]
        self.assertEqual(len(public), 384)
        free = 0
        for row in public:
            root, start, goal, edges, cut = braids.parse(row["problem"])
            kept = braids.reduce_edges(edges, cut)
            self.assertEqual(len(kept), 10)
            for deletion in (None, cut):
                assignments = possible(root, start, edges, deletion)
                self.assertTrue(assignments)
                self.assertEqual(assignments, possible(root, start, kept, deletion))
            both = bool(assignments & column(goal)) and bool(assignments & ~column(goal))
            self.assertEqual(braids.inspect(row)[2], both)
            free += both
        self.assertEqual(free, 192)
        _, stats = braids.audit(self.rows)
        self.assertEqual(stats[braids.TRAIN]["two_hop_free_correct"], 848)
        self.assertEqual(stats[braids.DEV]["two_hop_free_correct"], 384)

    def test_unsafe_reductions(self):
        edges = {("A", "B"): 1, ("B", "C"): 1, ("A", "C"): 0, ("C", "D"): 0}
        for edge in (("A", "B"), ("B", "C"), ("A", "C")):
            with self.assertRaises(ValueError):
                braids.reduce_edges(edges, edge)
        edges["A", "C"] = 1
        with self.assertRaisesRegex(ValueError, "parity"):
            braids.reduce_edges(edges, ("C", "D"))

    def test_missing_view_or_invalid_target(self):
        row = next(r for r in self.rows if r["family"] == "braided-paths")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            braids.audit(r for r in self.rows if r is not row)
        with self.assertRaisesRegex(ValueError, "target"):
            braids.inspect(dict(row, answer_exact={"after": [0]}))


if __name__ == "__main__":
    unittest.main()
