import tempfile, unittest
from pathlib import Path
from build import SPLITS
from score import load_split
import score_dual as v1
import score_triple as v2
from normalization_v2_audit import audit,paired_control

class TripleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v2.verify_sources()
        cls.rows={s:load_split(s) for s in SPLITS}
    def test_frozen_and_new_probes(self):
        for s,rows in self.rows.items():
            a=audit(rows)
            self.assertEqual(a["v1_frozen_positive"]["v2_accept"],a["v1_frozen_positive"]["total"])
            self.assertEqual(a["v1_frozen_negative"]["v2_accept"],0)
            self.assertEqual(a["all_negative"]["v2_accept"],0)
            self.assertEqual(a["all_unsupported"]["v2_accept"],0)
            self.assertEqual(sum(a[k]["previously_accepted_rejected"] for k in ("all_positive","all_negative","all_unsupported")),0)
        self.assertEqual(a["new_local_equivalent"]["newly_accepted"],96)
    def test_gold_and_monotonic(self):
        for rows in self.rows.values():
            for index in (0,-1):
                pred={r["id"]:r["accepted"][index] for r in rows}
                d=v2.triple(rows,pred)
                self.assertTrue(all(d[k]["overall"]["correct"]==180 for k in ("strict","v1","v2")))
    def test_explicit_local_aliases(self):
        old=v1.alias_map();extra=v2.extension_map()
        self.assertEqual(len(extra),8)
        for r in self.rows["test"]:
            g,l,q=r["group_id"],r["language"],r["question"]
            if g=="ticket-exchange" and l=="uk":
                for a in ("у Романа","в Романа","у Данила","в Данила"):
                    self.assertIsNone(v2.canonical(r,a,old,extra))
            if g=="plant-light" and l=="en":
                self.assertEqual(v2.canonical(r,"in bright light",old,extra),0)
                self.assertEqual(v2.canonical(r,"the shade",old,extra),1)
            if g=="shelf-label" and l=="uk":
                self.assertEqual(v2.canonical(r,"коробку",old,extra),1)
            if g not in ("shelf-label","plant-light"):
                for a in ("the thread basket","the button box","in bright light","коробку"):
                    self.assertEqual(v2.canonical(r,a,old,extra),v1.canonical(r,a,old))
    def test_paired_control(self):
        r=paired_control(self.rows["test"])
        self.assertEqual(r["changed_answers"],20)
        self.assertEqual(r["strict"]["regressed"],20)
        self.assertEqual(r["v1"]["regressed"],20)
        self.assertEqual(r["v2"]["regressed"],0)
        self.assertEqual(r["v2"]["group_macro_delta"],0)
    def test_prediction_schema_and_completeness(self):
        rs=self.rows["test"];p={r["id"]:r["answer"] for r in rs};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):v2.normalized(rs,p)
        with self.assertRaises(ValueError):v2.normalized(rs,dict(p,unknown="x"),False)
        self.assertEqual(sum(v2.normalized(rs,p,False).values()),179)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"p"
            for bad in ('{"id":"x","answer":"a","answer":"b"}','{"id":"x","answer":"a","extra":1}','{"id":"x","answer":"a"}\n{"id":"x","answer":"b"}'):
                f.write_text(bad)
                with self.assertRaises(ValueError):v2.predictions(f)
            f.write_text('{"id":"x","answer":"a"}')
            self.assertEqual(v2.predictions(f),{"x":"a"})
    def test_legacy_numbers_clocks_unchanged(self):
        old=v1.alias_map();extra=v2.extension_map()
        for rows in self.rows.values():
            for r in rows:
                if r["group_id"] in v1.NUMBER_GROUPS|v1.CLOCK_GROUPS:
                    ans=r["answer"]
                    for a in (ans,ans+".0",ans+" items",ans+" год","**"+ans+"**", "Answer - "+ans, "not "+ans):
                        self.assertEqual(v2.canonical(r,a,old,extra),v1.canonical(r,a,old))

if __name__=="__main__":unittest.main()
