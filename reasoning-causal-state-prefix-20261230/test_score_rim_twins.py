import unittest

from score_rim_twins import load_foils, load_outcomes, summarize


class ScoreTwinsTest(unittest.TestCase):
    def setUp(self):
        def key(world, side, states):
            return dict(world_id=world, lang="en", domain="places", variant=side, state=states,
                        edited_sentence=2, reset_sentence=3, length_band="short", condition="reset")

        base = key("a", "base", [0, 1, 0])
        edit = key("a", "edit", [0, 2, 0])
        b = key("b", "base", [0, 1, 0])
        self.index = {("state-held", i): row for i, row in enumerate(
            [(base, 1), (edit, 1), (base, 2), (edit, 2), (base, 3), (edit, 3), (b, 2)])}
        kinds = ("identical-prefix", "changed", "same-state")
        self.foils = [dict(split="state-held", row=i, donor_row=str(i ^ 1), kind=kinds[i//2]) for i in range(6)]
        self.foils.append(dict(split="state-held", row=6, donor_row="-", kind="unpaired"))

        def row(i, rung, flag):
            return dict(arm="loop" + rung, split="state-held", row=i, free_exact=str(flag))

        self.outputs = [row(i, "", int(i != 3)) for i in range(7)]
        self.outputs += [row(i, "/twin-identical", 1) for i in (0, 1)]
        self.outputs += [row(i, "/twin-foil", 0) for i in (2, 3)]
        self.outputs += [row(i, "/twin-follows", 1) for i in (2, 3)]
        self.outputs += [row(i, "/twin-sham", int(i != 5)) for i in (4, 5)]

    def report(self, outputs):
        foils = load_foils(self.foils, self.index)
        scores = load_outcomes(outputs, foils, "loop", "free_exact")
        return {r["kind"]: r for r in summarize(self.index, foils, scores)}

    def test_masks_separate_clean_and_all_worlds(self):
        report = self.report(self.outputs)
        metric = report["changed"]["metrics"]
        self.assertEqual(metric["donor_after_swap"], dict(exact=2, total=2))
        self.assertEqual(metric["reciprocal_donor_follow"], dict(exact=1, total=1))
        self.assertEqual(metric["clean_reciprocal_donor_follow"], dict(exact=0, total=0))
        self.assertEqual(report["same-state"]["metrics"]["clean_own_drop"], dict(exact=1, total=2))
        self.assertEqual(report["identical-prefix"]["metrics"]["changed_exact_flag"], dict(exact=0, total=2))
        self.assertEqual(report["unpaired"]["directed_rows"], 1)
        clean = [dict(r, free_exact="1") if r["row"] == 3 and r["arm"] == "loop" else r
                 for r in self.outputs]
        self.assertEqual(self.report(clean)["changed"]["metrics"]["clean_reciprocal_donor_follow"],
                         dict(exact=1, total=1))

    def test_rejects_bad_donor_or_kind(self):
        wrong = [dict(r) for r in self.foils]
        wrong[2]["donor_row"] = "6"
        with self.assertRaises(ValueError):
            load_foils(wrong, self.index)
        wrong = [dict(r) for r in self.foils]
        wrong[4]["kind"] = wrong[5]["kind"] = "changed"
        with self.assertRaises(ValueError):
            load_foils(wrong, self.index)

    def test_rejects_missing_or_duplicate_scores(self):
        with self.assertRaises(ValueError):
            self.report(self.outputs[:-1])
        with self.assertRaises(ValueError):
            self.report(self.outputs + self.outputs[:1])


if __name__ == "__main__":
    unittest.main()
