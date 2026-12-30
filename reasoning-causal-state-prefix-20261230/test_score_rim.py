import unittest

from score_rim import group_keys, load_index, load_scores, summarize


class PrefixScoreTest(unittest.TestCase):
    def setUp(self):
        self.base = dict(id="world/base", world_id="world", lang="uk", variant="base", domain="lamps",
                         state=[[0], [0], [1], [0]], length_band="short", condition="reset",
                         edited_sentence=3, reset_sentence=4, sentence_ends=[10, 20, 30, 40],
                         events=[["idle", []], ["apply", [0, 1]], ["restore", []]])
        self.edit = dict(self.base, id="world/edit", variant="edit", state=[[0], [0], [0], [0]])
        self.keys = {"state-held": {row["id"]: row for row in (self.base, self.edit)}}
        self.entries = [
            dict(id=row["id"], world_id="world", lang="uk", domain="lamps", sentence=n,
                 byte_end=10*n, split="state-held", row=4*i+n-1)
            for i, row in enumerate((self.base, self.edit)) for n in range(1, 5)]
        self.score = [dict(row, arm="loop", free_exact="0" if row["row"] == 6 else "1", result_exact="1")
                      for row in self.entries]

    def calculate(self, entries, scores, field="free_exact"):
        idx = load_index(entries, self.keys)
        values = load_scores(scores, idx, ["loop"], field)["loop"]
        return summarize(group_keys(self.keys), idx, values)[0]

    def test_region_counts_and_strict_trajectory(self):
        report = self.calculate(self.entries, self.score)
        self.assertEqual(report["strict_worlds"], dict(exact=0, total=1))
        self.assertEqual(report["paired_prefixes"], dict(
            before_edit=dict(exact=2, total=2), changed=dict(exact=0, total=1),
            after_reset=dict(exact=1, total=1), final=dict(exact=1, total=1)))
        self.assertEqual(report["single_no_op"], dict(exact=2, total=2))
        teacher = self.calculate(self.entries, self.score, "result_exact")
        self.assertEqual(teacher["strict_worlds"], dict(exact=1, total=1))

    def test_capped_index_excludes_missing_twin(self):
        report = self.calculate(self.entries[:4], self.score[:4])
        self.assertEqual(report["worlds_seen"], 1)
        self.assertEqual(report["strict_worlds"], dict(exact=0, total=0))
        self.assertEqual(report["paired_prefixes"]["final"], dict(exact=0, total=0))

    def test_invalid_join_rejected(self):
        with self.assertRaises(ValueError):
            self.calculate(self.entries, self.score[:-1])
        with self.assertRaises(ValueError):
            self.calculate(self.entries, self.score + self.score[:1])
        with self.assertRaises(ValueError):
            load_index([dict(self.entries[0], byte_end=11)], self.keys)
        with self.assertRaises(ValueError):
            load_index([self.entries[0], dict(self.entries[0], row=987)], self.keys)


if __name__ == "__main__":
    unittest.main()
