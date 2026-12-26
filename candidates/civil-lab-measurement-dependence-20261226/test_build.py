import unittest,copy,re,math
from fractions import Fraction as Q
from pathlib import Path
from collections import Counter,defaultdict
from build import rows,load,encode,ROOT,reference,answer,R,SPLITS,LANGS
from inverse_check import inverse,oracle
from score import evaluate,parse,ident
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=rows();cls.idx={ident(r):r for r in cls.rs}
    def test_counts_unique_and_splits(self):
        r=self.rs;self.assertEqual(Counter(x["split"] for x in r),{"train":1728,"dev":864,"test":864})
        self.assertEqual(len({x["prompt"] for x in r}),3456)
        st,fs=load()
        for key,get in [("group",lambda x:[x["group"]]),("form",lambda x:[x["form"]]),("names",lambda x:x["names"])]:
            val={s:{v for x in st.values() if x["split"]==s for v in get(x)} for s in SPLITS}
            for i,s in enumerate(SPLITS):
                for t in SPLITS[i+1:]:self.assertFalse(val[s]&val[t],key)
    def test_independent_inverse(self):
        for r in self.rs:self.assertEqual(inverse(r["prompt"]),{k:r[k] for k in inverse(r["prompt"])})
    def test_copy_twins_and_bilingual(self):
        for r in self.rs:
            k=list(ident(r)); k[7]=1 if r["copy"]!=1 else -1
            self.assertEqual(r["answer"],self.idx[tuple(k)]["answer"])
            self.assertEqual(r["weight"],self.idx[tuple(k)]["weight"])
            k=list(ident(r));k[1]="uk" if r["language"]=="en" else "en"
            self.assertEqual(r["answer"],self.idx[tuple(k)]["answer"])
    def test_swap_and_complement(self):
        for r in self.rs:
            k=list(ident(r));k[2],k[3]=k[3],k[2]
            self.assertEqual(r["answer"],self.idx[tuple(k)]["answer"])
            k=list(ident(r));k[2]=1-k[2];k[3]=1-k[3];k[4]=None if k[4] is None else 1-k[4]
            self.assertEqual(parse(r["answer"])[2]+parse(self.idx[tuple(k)]["answer"])[2],1)
    def test_probability_examples(self):
        self.assertEqual(reference((1,1,None),False,Q(3,4),Q(2,3))[0],Q(9,10))
        self.assertEqual(reference((1,1,None),True,Q(3,4),Q(2,3))[0],Q(21,26))
        self.assertEqual(reference((1,0,None),True,Q(3,4),Q(2,3))[0],Q(1,2))
        self.assertEqual(reference((1,1,0),True,Q(3,4),Q(2,3))[0],Q(21,31))
    def test_weight_normalization(self):
        # Each missingness and copy/design/language setting separately normalized.
        sums=defaultdict(Q)
        for r in self.rs:sums[r["group_id"],r["language"],r["c"] is None,r["shared"],r["swap"],r["copy"]]+=Q(r["weight"])
        self.assertTrue(all(v==1 for v in sums.values()))
    def test_reliability_swap_same_tokens(self):
        for r in self.rs:
            if r["swap"]:continue
            k=list(ident(r));k[6]=1;other=self.idx[tuple(k)]
            self.assertEqual(Counter(re.findall(r"\d+/\d+|\w+|[^\w\s]",r["prompt"])),Counter(re.findall(r"\d+/\d+|\w+|[^\w\s]",other["prompt"])))
            self.assertEqual(len(r["prompt"].encode()),len(other["prompt"].encode()))
    def test_copy_drift_and_missing(self):
        r=next(x for x in self.rs if x["copy"]==0)
        lines=r["prompt"].splitlines();lines[-2]+=" changed"
        with self.assertRaises(ValueError):inverse("\n".join(lines))
        r=next(x for x in self.rs if x["c"] is None);self.assertEqual(parse(r["answer"])[0],2)
    def test_score_coverage_and_grammar(self):
        rs=[r for r in self.rs if r["split"]=="dev"];p={r["id"]:r["answer"] for r in rs}
        q=evaluate(rs,p);self.assertEqual(q["counts"]["all:joint"],[864,864]);self.assertEqual(q["model_implied"]["valid_probability_mass"],1)
        self.assertEqual(parse("3 2 2/4"),(3,2,None));self.assertEqual(parse("3 2 5/4"),(3,2,None));self.assertEqual(parse("3 2 1/2 extra"),(None,)*3)
        p={r["id"]:"3 2 unknown" for r in rs};q=evaluate(rs,p);self.assertEqual(q["counts"]["all:probability_coverage"],[0,864]);self.assertIsNone(q["model_implied"]["expected_nll_valid"]);self.assertEqual(q["counts"]["uk:probability_coverage"],[0,432]);self.assertEqual(q["counts"]["en:probability_coverage"],[0,432])
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):evaluate(rs,p)
    def test_gzip(self):
        for s in SPLITS:
            for l in LANGS:
                self.assertEqual((ROOT/f"{s}.{l}.jsonl.gz").read_bytes(),encode([x for x in self.rs if x["split"]==s and x["language"]==l]))
if __name__=="__main__":unittest.main()
