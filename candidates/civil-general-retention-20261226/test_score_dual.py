import tempfile,unittest
from pathlib import Path
from score_dual import *
from normalization_audit import audit,probes
class DualScore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify_sources();cls.rows={s:load_split(s) for s in SPLITS}
    def test_gold_aliases(self):
        for rs in self.rows.values():
            for index in (0,-1):
                pred={r["id"]:r["accepted"][index].upper()+"." for r in rs}
                self.assertTrue(all(exact(rs,pred).values()))
                self.assertTrue(all(normalized(rs,pred).values()))
    def test_all_probes(self):
        for rs in self.rows.values():
            counts=audit(rs)
            self.assertGreater(counts["all_positive"]["strict_error"],0)
            self.assertEqual(counts["all_positive"]["normalized_error"],0)
            self.assertEqual(counts["all_negative"]["normalized_error"],0)
    def test_opposing_aliases(self):
        a=alias_map()
        for rs in self.rows.values():
            by={(r["group_id"],r["language"],r["question"],r["world"]):r for r in rs}
            for r in rs:
                other=by[r["group_id"],r["language"],r["question"],"changed" if r["world"]!="changed" else "base"]
                self.assertNotEqual(canonical(r,r["answer"],a),canonical(r,other["answer"],a))
    def test_type_specific(self):
        self.assertEqual(numeric("двадцять два","uk"),22)
        self.assertEqual(numeric("twenty-two","en"),22)
        self.assertEqual(numeric("22.0","en"),22)
        self.assertIsNone(numeric("22,0","en"))
        self.assertEqual(clock("at 4:55 p.m","en"),16*60+55)
        self.assertEqual(clock("о 16.55","uk"),16*60+55)
        for x in ("24:00","16:60","16:55 am","16:55/17:05","not 16:55"):
            self.assertIsNone(clock(x,"en"))
    def test_strict_and_normalized(self):
        rs=self.rows["test"];before={r["id"]:r["answer"] for r in rs}
        after={r["id"]:("Відповідь: " if r["language"]=="uk" else "Answer: ")+r["answer"] for r in rs}
        s=dual(rs,after)
        self.assertEqual(s["strict"]["overall"]["correct"],0)
        self.assertEqual(s["normalized"]["overall"]["correct"],180)
        self.assertEqual(s["newly_accepted"],180)
        c=dual(rs,before,after)
        self.assertEqual(c["strict"]["group_macro_delta"],-1)
        self.assertEqual(c["normalized"]["group_macro_delta"],0)
    def test_missing_extra_and_duplicate_keys(self):
        rs=self.rows["test"];p={r["id"]:r["answer"] for r in rs};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):normalized(rs,p)
        self.assertEqual(sum(normalized(rs,p,False).values()),179)
        with self.assertRaises(ValueError):normalized(rs,dict(p,unknown="x"),False)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"p";f.write_text('{"id":"x","answer":"a","answer":"b"}\n')
            with self.assertRaises(ValueError):predictions(f)
    def test_format_view(self):
        counts=[]
        for s,rs in self.rows.items():
            v=[format_view(r) for r in rs]
            counts.append(sum(r["prompt"]!=x["prompt"] for r,x in zip(rs,v)))
            for r,x in zip(rs,v):
                self.assertEqual({k:y for k,y in r.items() if k!="prompt"},{k:y for k,y in x.items() if k!="prompt"})
        self.assertEqual(counts,[0,6])
if __name__=="__main__":unittest.main()
