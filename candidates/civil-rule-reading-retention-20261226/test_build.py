"""Finite oracle, split, counterfactual, and scoring regressions."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import tempfile,unittest
from build import ROOT,OPS,SPLITS,LANGS,WORLDS,LABELS,ASYMMETRIC,label,load,rows,encoded
from inverse_check import independent,inverse
from score import score,read,canonical
class TestRulePanel(unittest.TestCase):
    def setUp(self):
        self.rs=rows();self.ss={s["group_id"]:s for s in load()}
    def test_frozen_splits(self):
        self.assertEqual(len(self.ss),48);self.assertEqual(len(self.rs),672)
        self.assertEqual(len({r["id"] for r in self.rs}),672)
        self.assertEqual(len({r["prompt"] for r in self.rs}),672)
        for sp,n,g in (("dev",224,16),("test",448,32)):
            rs=[r for r in self.rs if r["split"]==sp]
            self.assertEqual(len(rs),n);self.assertEqual(len({r["group_id"] for r in rs}),g)
            self.assertEqual((ROOT/f"{sp}.jsonl.gz").read_bytes(),encoded(rs))
            self.assertEqual(set(Counter(r["operation"] for r in rs).values()),{n//8})
            self.assertTrue(all(r["eval_only"] for r in rs))
        self.assertFalse((ROOT/"train.jsonl.gz").exists())
    def test_exhaustive_oracles(self):
        for op in OPS:
            for v in product("01?",repeat=3):
                r="".join(v);self.assertEqual(label(op,r),independent(op,r),(op,r))
    def test_rendered_labels(self):
        for r in self.rs:self.assertEqual(inverse(r,self.ss),r["answer"],r["id"])
    def test_decisive_and_nondecisive_missing(self):
        for op,v,gold in (("and_or","11?","Y"),("and_or","?10","U"),("or_and","1??","Y"),
                          ("exception","11?","U"),("exception","00?","N"),("override","??1","Y"),
                          ("exactly_one","11?","N"),("exactly_one","10?","U"),
                          ("at_least_two","11?","Y"),("at_least_two","00?","N"),
                          ("all_or_none","10?","N"),("all_or_none","11?","U"),
                          ("switch","?11","Y"),("switch","?10","U"),("switch","0?0","N")):
            self.assertEqual(label(op,v),gold)
    def test_controlled_contrasts(self):
        for g,s in self.ss.items():
            for lang in LANGS:
                m={r["world"]:r for r in self.rs if r["group_id"]==g and r["language"]==lang}
                diff=lambda u,v:[i for i,(a,b) in enumerate(zip(m[u]["prompt"].splitlines(),m[v]["prompt"].splitlines())) if a!=b]
                b=m["base"];c=m["changed"];u=m["missing"];z=m["irrelevant"];p=m["partial_decided"]
                self.assertEqual(len(diff("base","changed")),1);self.assertEqual(diff("base","changed"),diff("base","missing"))
                self.assertEqual(diff("base","irrelevant"),[5]);self.assertEqual(b["answer"],z["answer"])
                self.assertNotEqual(b["answer"],c["answer"]);self.assertEqual(u["answer"],LABELS[lang]["U"])
                self.assertNotEqual(p["answer"],LABELS[lang]["U"])
                self.assertEqual(s["records"]["missing"].count("?"),s["records"]["partial_decided"].count("?"))
    def test_equal_count_permutation_twins(self):
        for g,s in self.ss.items():
            a,b=s["records"]["perm_a"],s["records"]["perm_b"]
            self.assertNotEqual(a,b)
            self.assertEqual(Counter(a),Counter(b))
            self.assertEqual(label(s["operation"],a)!=label(s["operation"],b),s["operation"] in ASYMMETRIC)
            for lang in LANGS:
                m={r["world"]:r for r in self.rs if r["group_id"]==g and r["language"]==lang}
                ra,rb=m["perm_a"],m["perm_b"]
                self.assertEqual(ra["answer"]!=rb["answer"],s["operation"] in ASYMMETRIC)
                self.assertEqual(inverse(ra,self.ss),ra["answer"])
                self.assertEqual(inverse(rb,self.ss),rb["answer"])
    def test_translation_polarity(self):
        for g in self.ss:
            m={(r["world"],r["language"]):r["answer"] for r in self.rs if r["group_id"]==g}
            for w in WORLDS:self.assertEqual({"yes":"так","no":"ні","unknown":"невідомо"}[m[w,"en"]],m[w,"uk"])
    def test_inverse_reads_actual_facts(self):
        r=next(r for r in self.rs if r["group_id"]=="book-display" and r["language"]=="en" and r["world"]=="base")
        self.assertEqual(inverse({**r,"answer":"no","world":"missing"},self.ss),"yes")
        m={q["world"]:q for q in self.rs if q["group_id"]==r["group_id"] and q["language"]=="en"}
        self.assertEqual(inverse({**r,"prompt":m["missing"]["prompt"]},self.ss),"unknown")
        ls=r["prompt"].splitlines();ls[2:5]=ls[2:5][::-1]
        self.assertEqual(inverse({**r,"prompt":"\n".join(ls)},self.ss),"yes")
        ls[2]=ls[3]
        with self.assertRaises(ValueError):inverse({**r,"prompt":"\n".join(ls)},self.ss)
    def test_gold_and_stale(self):
        for sp in SPLITS:
            rs=[r for r in self.rs if r["split"]==sp]
            g=score(rs,{r["id"]:r["answer"] for r in rs})
            self.assertEqual(g["overall"]["correct"],len(rs))
            m={(r["group_id"],r["language"]):r["answer"] for r in rs if r["world"]=="base"}
            p={r["id"]:m[r["group_id"],r["language"]] for r in rs}
            s=score(rs,p)
            self.assertEqual(s["both_base_changed"][0],0)
            self.assertEqual(s["both_base_missing"][0],0)
            self.assertEqual(s["both_base_irrelevant"][0],s["both_base_irrelevant"][1])
            p.pop(next(iter(p)))
            with self.assertRaises(ValueError):score(rs,p)
    def test_whole_answer_and_reader(self):
        self.assertEqual(canonical("  ТАК "),"так")
        for x in ("yes yes","yes, no","unknown because ...","yes.","yes\nno"):
            self.assertNotIn(canonical(x),LABELS["en"].values())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"pred.jsonl"
            p.write_text('{"id":"i","answer":"unknown"}\n')
            self.assertEqual(read(p),{"i":"unknown"})
            for s in ('{"id":"i","id":"j","answer":"yes"}\n','{"id":"i","answer":true}\n',
                      '{"id":"i","answer":"yes"}\n{"id":"i","answer":"no"}\n'):
                p.write_text(s)
                with self.assertRaises(ValueError):read(p)
if __name__=="__main__":unittest.main()
