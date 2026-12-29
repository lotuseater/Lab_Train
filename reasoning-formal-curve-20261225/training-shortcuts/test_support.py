import json
import unittest

from audit import HERE, load
from support import inventory, pinned_held, score_depth


class DepthSupportTest(unittest.TestCase):
    def test_independent_support_and_token_receipt_rows(self):
        census, fixtures = inventory()
        self.assertEqual(census, json.loads((HERE / "data/SUPPORT.json").read_text()))
        self.assertEqual(len(fixtures), 41724)
        report = census["census"]
        self.assertEqual(report["logic/screened"]["by_depth"]["logic/depth-5"]["unique_source_worlds"], 16)
        self.assertEqual(report["chance/screened"]["by_depth"]["backward/depth-3"]["unique_source_worlds"], 47)
        self.assertEqual(report["logic/held"]["by_depth"]["logic/depth-5"]["unique_source_worlds"], 2)
        self.assertEqual(census["held_shortcuts"]["chance_clean"]["backward/depth-3"]["unique_source_worlds"], 2)
        receipt = json.loads((HERE / "data/CE-SUPPORT.json").read_text())["counts"]
        for name in ("logic/original", "logic/screened", "chance/original", "chance/screened"):
            self.assertEqual(receipt[name]["rows"], report[name]["all"]["rows"])
            for cell, values in report[name]["by_depth"].items():
                self.assertEqual(receipt[name + "/" + cell]["rows"], values["rows"])

    def test_raw_reply_macro_is_equal_depth_weighted(self):
        logic = "w72-tollens"
        keys = list(pinned_held(load(logic)))
        at_depth_five = [dict(id=r["id"], answer=r["answer"]) for r in keys if r["depth"] == 5]
        result = score_depth(logic, at_depth_five)["by_family"]["logic"]
        self.assertEqual(result["depths"]["depth-5"]["sign_pairs"]["complete"], 2)
        self.assertEqual(result["depths"]["depth-5"]["path_pairs"]["complete"], 1)
        self.assertEqual(result["macro_depth"]["row_accuracy"], {"depths": 5, "mean": 0.2})
        self.assertEqual(result["macro_depth"]["sign_pairs"], {"depths": 5, "mean": 0.2})
        chance = "w72-chance-evidence"
        keys = list(pinned_held(load(chance)))
        exact = [dict(id=r["id"], answer=r["answer"]) for r in keys]
        result = score_depth(chance, exact)
        self.assertEqual(result["held_screened"]["by_family"]["backward"]["depths"]["depth-3"]
                         ["groups"]["backward"]["complete"], 2)
        self.assertNotIn("independent-roots", result["held_screened"]["by_family"])
        for family in ("causal", "backward", "independent-roots"):
            self.assertEqual(result["by_family"][family]["macro_depth"]["complete_groups"],
                             {"depths": 3, "mean": 1.0})
