import unittest,re
from collections import Counter
from itertools import product
from pathlib import Path
from build import rows,load,ROOT,encode,SPLITS,LANGS,KIND,OPS,answer,calc
from inverse_check import inverse,oracle
from score import score,parse,mask,identity,expected_exchange,BAD
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=rows();cls.idx={identity(r):r for r in cls.rs}
        cls.dev=[r for r in cls.rs if r["split"]=="dev"]
    def test_splits(self):
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":3456,"dev":1728,"test":1728})
        st,forms=load()
        for get in (lambda x:(x["group"],),lambda x:(x["form"],),lambda x:x["names"],lambda x:x["nums"]):
            sets={s:{a for x in st.values() if x["split"]==s for a in get(x)} for s in SPLITS}
            for i,s in enumerate(SPLITS):
                for t in SPLITS[i+1:]:self.assertFalse(sets[s]&sets[t])
    def test_inverse_every_row(self):
        for r in self.rs:
            self.assertTrue(all(r[k]==v for k,v in inverse(r["prompt"]).items()))
    def test_gzip_and_unique(self):
        self.assertEqual(len({r["prompt"] for r in self.rs}),6912)
        for s,l in product(SPLITS,LANGS):
            self.assertEqual((ROOT/f"{s}.{l}.jsonl.gz").read_bytes(),encode([r for r in self.rs if (r["split"],r["language"])==(s,l)]))
    def test_matched_swaps(self):
        for r in self.rs:
            for axis in ("orientation","target"):
                i=("group_id","language","case_index","shift","op","target","orientation").index(axis)
                if r[axis]:continue
                k=list(identity(r));k[i]=1;t=self.idx[tuple(k)]
                self.assertEqual(Counter(re.findall(r"\w+|[^\w\s]",r["prompt"])),Counter(re.findall(r"\w+|[^\w\s]",t["prompt"])))
                self.assertEqual(len(r["prompt"].encode()),len(t["prompt"].encode()))
    def test_paired_foil_and_translation(self):
        for r in self.rs:
            k=list(identity(r));k[1]="en" if r["language"]=="uk" else "uk"
            self.assertEqual(r["answer"],self.idx[tuple(k)]["answer"])
            if r["target"]==0:
                k=list(identity(r));k[3]=5 if r["shift"]==1 else 1
                self.assertEqual(r["answer"],self.idx[tuple(k)]["answer"])
    def test_edge_arithmetic_exhaustive(self):
        for op,p,q in product(OPS,(None,*range(-5,6)),(None,*range(-5,6))):
            self.assertEqual(calc(op,(p,q)),oracle(op,p,q))
        self.assertEqual(calc("*",(None,0)),None);self.assertEqual(calc("-",(4,4)),0)
    def test_score_and_coverage(self):
        p={r["id"]:r["answer"] for r in self.dev};r=score(self.dev,p)
        self.assertEqual(r["counts"]["all:joint"],[1728,1728])
        for axis in ("orientation","target","shift","language","op"):
            n=1728 if axis=="op" else 864
            self.assertEqual(r["pairs"][axis+":joint_endpoint_and_delta"],[n,n])
        for k in ("operand_zero","operand_equal_defined","operand_opposite_defined","operand_undefined","result_zero","result_undefined"):self.assertGreater(r["inventory"][k],0)
        opco=r["pairs"]["op:coincident_scalar:both_joint"][1]
        self.assertEqual(opco,sum(r["pairs"].get("op:coincident_"+k+":both_joint",[0,0])[1] for k in ("undefined","zero","nonzero")))
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.dev,p)
    def test_invalid_result_and_mask(self):
        p={r["id"]:"bad bad "+r["answer"].split()[2] for r in self.dev};x=score(self.dev,p)
        self.assertEqual(x["counts"]["all:result"],[1728,1728]);self.assertEqual(x["counts"]["all:joint"],[0,1728])
        self.assertEqual(x["counts"]["all:correct_result_invalid_selection"],[1728,1728])
        self.assertEqual(x["pairs"]["orientation:full_pair_parse"],[0,864])
        self.assertEqual(mask((BAD,None,0),(0,None,0)),"?00")
    def test_exchange_classes(self):
        self.assertEqual(expected_exchange((0,0,0),(0,0,0),"-"),"same_equal")
        self.assertEqual(expected_exchange((None,None,None),(None,None,None),"*"),"same_undefined")
        self.assertEqual(expected_exchange((None,0,None),(0,None,None),"*"),"changed_undefined_invariance")
        self.assertEqual(expected_exchange((3,-3,0),(-3,3,0),"+"),"changed_commutative_invariance")
        self.assertEqual(expected_exchange((3,-3,6),(-3,3,-6),"-"),"changed_noncommutative")
    def test_reverse_and_missing_controls(self):
        from diagnostics import predict
        p={r["id"]:predict(r,"reverse_own") for r in self.dev};x=score(self.dev,p)
        self.assertEqual(x["counts"]["all:own_consistency"],[1728,1728])
        self.assertEqual(x["counts"]["all:result"],[1440,1728])
        self.assertEqual(x["counts"]["all:joint"],[576,1728])
        self.assertEqual(x["pairs"]["orientation:mask_correct"],[864,864])
        self.assertEqual(x["pairs"]["orientation:joint_endpoint_and_delta"],[288,864])
        p={r["id"]:predict(r,"missing_as_zero") for r in self.dev};x=score(self.dev,p)
        self.assertEqual(x["kind_confusion"]["result"]["undefined->zero"],336)
        self.assertEqual(x["kind_confusion"]["result"]["undefined->nonzero"],96)
    def test_inverse_bad_source(self):
        r=self.rs[0];p=r["prompt"].splitlines();p[-1]=p[-1].replace("«", "«unknown-",1)
        with self.assertRaises(ValueError):inverse("\n".join(p))
if __name__=="__main__":unittest.main()
