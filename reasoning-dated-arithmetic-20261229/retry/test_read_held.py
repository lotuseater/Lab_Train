import unittest

from read_held import HERE, MARKERS, inspect_completion, obsolete_notices, read, report
from panel import response


def gold(row):
    return response(row["language"], row["equations"], row["evidence"], row["answer"])


class RetryReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(HERE.parent / "data/held-key.jsonl.gz")

    def fixture(self, lang):
        for row in self.keys:
            if row["language"] != lang:
                continue
            fields = {step["id"]: step for step in row["worked"] if "support" in step}
            old = obsolete_notices(row, fields)["X"]
            if old:
                return row, fields["X"], next(iter(old.items()))
        self.fail("no superseded X")

    def test_frozen_panel_reference_passes_and_missing_counts(self):
        predictions = [{"id": row["id"], "answer": gold(row)} for row in self.keys]
        metrics = report(self.keys, predictions)
        self.assertEqual(metrics["official_raw"], metrics["after_recognized_trace"])
        self.assertEqual(metrics["official_raw"]["quartets"]["complete"], 1440)
        self.assertEqual(metrics["official_raw"]["twins"]["complete"], 1920)
        self.assertEqual(metrics["official_raw"]["worlds"]["complete"], 240)
        all_rows = metrics["diagnostics"]["all"]
        for kind in ("copied", "operator", "derived", "default"):
            self.assertGreater(all_rows[f"{kind}_total"], 0)
            self.assertEqual(all_rows[f"{kind}_correct"], all_rows[f"{kind}_total"])
        self.assertEqual(all_rows["rows_with_unresolved_stale"], 0)
        self.assertEqual(report(self.keys[:1], [])["diagnostics"]["all"]["missing"], 1)
        with self.assertRaises(ValueError):
            report(self.keys[:1], [predictions[0], predictions[0]])

    def test_retry_requires_correct_replacement_and_does_not_change_raw_score(self):
        for lang, (trial, check, retry, use, first) in MARKERS.items():
            row, current, (old_id, old_value) = self.fixture(lang)
            attempt = f"{trial}: X = {old_value:02d} [{old_id}]."
            replacement = f"{use}: X = {current['value']:02d} [{current['support'][0]}]."
            order = f"{trial}: Q = P + X.\n{retry}.\n{first}: {row['equations'][0]}.\n"
            canonical = gold(row)
            raw = f"{attempt}\n{retry}.\n{replacement}\n{order}{canonical}"
            result = report([row], [{"id": row["id"], "answer": raw}])
            self.assertEqual(result["official_raw"]["fields"]["all"]["complete"], 0)
            self.assertEqual(result["after_recognized_trace"]["fields"]["all"]["complete"], 1)
            counts = result["diagnostics"]["all"]
            self.assertEqual(counts["first_step_exact"], 1)
            self.assertEqual(counts["order_retry_markers"], 1)
            self.assertEqual(counts["stale_explicit_retracted"], 1)
            self.assertEqual(counts["rows_with_unresolved_stale"], 0)
            for variant in (
                f"{attempt}\n{retry}.",
                f"{attempt}\n{check}.\n{replacement}",
                f"{attempt}\n{retry}.\n{use}: X = {current['value']:02d} [{old_id}].",
                f"{attempt}\n{retry}.\n{use}: R = {current['value']:02d} [{current['support'][0]}].",
            ):
                _, counts = inspect_completion(row, variant)
                self.assertEqual(counts["stale_explicit_retracted"], 0)
                self.assertEqual(counts["stale_explicit_unresolved"], 1)
            noisy = f"Extra text\n{canonical}"
            result = report([row], [{"id": row["id"], "answer": noisy}])
            self.assertEqual(result["after_recognized_trace"]["fields"]["all"]["complete"], 0)
            self.assertEqual(result["diagnostics"]["all"]["diagnostic_suffix_only"], 1)

    def test_positional_operand_distinguishes_stale_from_number_collision(self):
        row, _, (old_id, old_value) = self.fixture("en")
        canonical = gold(row).splitlines()
        first = canonical[0].split()
        first[0] = str(old_value)
        canonical[0] = " ".join(first)
        _, counts = inspect_completion(row, "\n".join(canonical))
        self.assertEqual(counts["rows_with_unresolved_stale"], 0)
        extra = canonical[1].split()
        extra[2] = str(old_value)
        canonical[1] = " ".join(extra)
        canonical[-2] += f" {old_id}"
        _, counts = inspect_completion(row, "\n".join(canonical))
        self.assertEqual(counts["stale_body_operands"], 1)
        _, partial = inspect_completion(row, "\n".join(canonical[:2]))
        self.assertEqual(partial["stale_body_operands"], 1)
        self.assertEqual(partial["diagnostic_partial_body"], 1)
        self.assertEqual(counts["stale_support_ids"], 1)
        self.assertEqual(counts["rows_with_unresolved_stale"], 1)

    def test_future_change_does_not_make_current_value_obsolete(self):
        for row in self.keys:
            fields = {step["id"]: step for step in row["worked"] if "support" in step}
            records = {notice["id"]: notice for notice in row["statements"]}
            for change in row["changes"]:
                prior = records[change["supersedes"]]
                notice = records[change["id"]]
                if (prior["id"] in fields[prior["field"]]["support"]
                        and (notice["observed"] > row["observed"]
                             or notice["start"] > row["effective"])):
                    self.assertNotIn(prior["id"], obsolete_notices(row, fields)[prior["field"]])
                    return
        self.fail("no future correction fixture")
