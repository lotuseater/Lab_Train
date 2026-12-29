import json
from pathlib import Path
import tempfile
import unittest

from audit import HERE, load
from feature_audit import audit, feature_row, pearson
from feature_twins import build


class LogicFeatureTest(unittest.TestCase):
    def test_correlation_reporting(self):
        result = json.loads(json.dumps(audit(), sort_keys=True))
        frozen = json.loads((HERE / "data/FEATURE-AUDIT.json").read_text())
        self.assertEqual(result, frozen)
        w72 = result["cells"]["w72/train"]
        self.assertAlmostEqual(w72["3"]["pearson_one_vs_rest"]["rules"]["unknown"]["r"], 0.6590383571)
        self.assertAlmostEqual(w72["5"]["pearson_one_vs_rest"]["forward_closure_depth"]["unknown"]["r"], -1)
        self.assertIsNone(pearson([1, 1], [0, 1]))
        self.assertNotIn("pearson_one_vs_rest", result["cells"]["tollens/held-path"]["5"])

    def test_twins_rebuild_and_single_edit(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes())
        module = load("w72-tollens")
        rows = list(module.read(HERE / "data/feature-twins-train.jsonl.gz"))
        self.assertEqual(len({r["world_id"] for r in rows}), 240)
        for source, edited in zip(rows[::2], rows[1::2], strict=True):
            self.assertEqual(source["group_id"], edited["group_id"])
            self.assertEqual(source["question"], edited["question"])
            self.assertIn(source["answer"], {"true", "false"})
            self.assertEqual(edited["answer"], "unknown")
            self.assertEqual(feature_row(source), feature_row(edited))
            ss, es = source["statements"], edited["statements"]
            self.assertEqual([i for i, (a, b) in enumerate(zip(ss, es, strict=True)) if a != b], [source["edit_statement"]])
            field = source["edit_field"]
            i = source["edit_statement"]
            self.assertEqual(ss[i][0], es[i][0])
            padding = source["shared_padding_rules"]
            base = ss[:-(padding + 1)] if padding else ss
            self.assertIn(es[i][1][field], {v for _, attrs in base for k, v in attrs.items()
                                           if k.startswith("trait")})
            self.assertEqual({k for k in ss[i][1] if ss[i][1][k] != es[i][1][k]}, {field})
            self.assertEqual([j for j, (a, b) in enumerate(zip(module.base_sentences(source),
                                                                   module.base_sentences(edited), strict=True))
                              if a != b], [i])
