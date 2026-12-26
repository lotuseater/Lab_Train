import unittest,json
from collections import defaultdict
from diagnostics import features
from build import build,ROOT
class Diagnostics(unittest.TestCase):
    def test_frozen_shape_features(self):
        d=defaultdict(list)
        for r in build():d[r["group_id"],r["language"],r["order"]].append(r)
        self.assertEqual(len(d),64)
        for rs in d.values():
            for pos in (False,True):
                fs=[features(r["prompt"],pos) for r in rs]
                self.assertTrue(all(f==fs[0] for f in fs))
    def test_recorded_diagnostic_totals(self):
        r=json.loads((ROOT/"DIAGNOSTICS.json").read_text())
        self.assertEqual(r["shape_equal_rows"],{"global":512,"position":512})
        self.assertEqual(r["prior"]["right_rows"],14360)
        self.assertEqual(r["cross_split"]["exact_matches"],0)
        self.assertEqual(r["prior"]["exact_matches"],0)
        for methods in r["structural"].values():
            for m in methods.values():
                for s in ("dev","test"):
                    self.assertEqual(m[s]["total"],64)
                    self.assertEqual(m[s]["correct"],16)
                    self.assertEqual(m[s]["paired_total"],192)
                    self.assertEqual(m[s]["paired_both_correct"],0)
        for methods in r["word_ngrams"].values():
            for m in methods.values():
                for s in ("dev","test"):
                    self.assertEqual((m[s]["correct"],m[s]["total"],m[s]["both_correct"],m[s]["pairs"]),(16,64,0,192))
if __name__=="__main__":unittest.main()
