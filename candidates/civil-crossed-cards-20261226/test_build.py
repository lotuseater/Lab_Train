import unittest,json,re,hashlib
from collections import Counter
from itertools import product
from build import *
from inverse import inverse,oracle
from score import score,ident
from audit import margins,old_views,baselines,view
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=[r for s in SPLITS for r in read_split(s)];cls.dev=[r for r in cls.rs if r["split"]=="dev"];cls.ix={ident(r):r for r in cls.rs}
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":13824,"dev":6912,"test":6912})
        self.assertEqual(len({r["id"] for r in self.rs}),27648)
        self.assertEqual(len({r["prompt"] for r in self.rs}),27648)
    def test_disjoint(self):
        st,_=load()
        for get in (lambda x:(x["group"],),lambda x:(x["form"],),lambda x:x["names"],lambda x:x["nums"]):
            ss=[{y for x in st.values() if x["split"]==s for y in get(x)} for s in SPLITS]
            for i in range(3):
                for j in range(i):self.assertFalse(ss[i]&ss[j])
    def test_inverse_every_row(self):
        for r in self.rs:
            z,redacted=inverse(r["prompt"]);self.assertTrue(all(r[k]==v for k,v in z.items()))
            self.assertEqual(redacted.count("[TARGET CARD REDACTED]"),1)
            self.assertEqual(r["id"],"cccc-"+hashlib.sha256(json.dumps(ident(r),separators=(",",":")).encode()).hexdigest())
    def test_margins(self):
        m=margins(self.rs);self.assertEqual([m[s]["cells"] for s in SPLITS],[96,48,48])
        # deleting even one record is detected.
        with self.assertRaises(ValueError):margins(self.rs[1:])
    def test_redacted_invariance(self):
        # Once target card is removed, every target case is literally indistinguishable for a fixed foil.
        seen={}
        for r in self.rs:
            z=ident(r);target_axis=2 if r["target"]==0 else 3;k=z[:target_axis]+z[target_axis+1:]
            p=inverse(r["prompt"])[1]
            if k in seen:self.assertEqual(p,seen[k])
            else:seen[k]=p
        self.assertEqual(len(seen),27648//12)
    def test_matched_twins(self):
        for r in self.rs:
            if r["orientation"] or r["target"]:continue
            for axis in ("orientation","target"):
                k=list(ident(r));k[("group_id","language","case_a","case_b","op","target","orientation").index(axis)]=1;s=self.ix[tuple(k)]
                self.assertEqual(Counter(re.findall(r"\w+|[^\w\s]",r["prompt"])),Counter(re.findall(r"\w+|[^\w\s]",s["prompt"])))
                self.assertEqual(len(r["prompt"].encode()),len(s["prompt"].encode()))
    def test_bilingual(self):
        for r in self.rs:
            if r["language"]=="en":
                k=list(ident(r));k[1]="uk";self.assertEqual(r["answer"],self.ix[tuple(k)]["answer"])
    def test_determinism(self):
        for p in ROOT.glob("*.jsonl.gz"):
            s,g,l=p.name.split(".")[:3];rr=[r for r in rows() if (r["split"],r["group_id"],r["language"])==(s,g,l)]
            self.assertEqual(p.read_bytes(),encode(rr))
    def test_math(self):
        for op,p,q in product(OPS,(None,*range(-5,6)),(None,*range(-5,6))):self.assertEqual(calc(op,(p,q)),oracle(op,p,q))
    def test_score_gold(self):
        p={r["id"]:r["answer"] for r in self.dev};s=score(self.dev,p)
        self.assertEqual(s["counts"]["all"]["joint"],6912)
        self.assertEqual(s["pairs"]["foil_case"]["joint_endpoint_delta"],6912)
        self.assertEqual(s["pairs"]["foil_case:scalar_invariant"]["pairs"],6912)
        self.assertEqual(s["pairs"]["orientation"]["pairs"],3456)
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.dev,p)
    def test_bad_grammar(self):
        x=self.rs[0]["prompt"].splitlines();x[-1]=x[-1].replace("«","«foreign-",1)
        with self.assertRaises(ValueError):inverse("\n".join(x))
    def test_old_redaction(self):
        b=baselines(old_views())
        self.assertEqual(b["target_case"]["with_foil"]["correct"],864)
        self.assertEqual(b["target_case"]["no_foil"]["correct"],144)
        self.assertEqual(b["scalar"]["with_foil"]["correct"],1080)
        self.assertEqual(b["scalar"]["no_foil"]["correct"],864)
    def test_new_redaction(self):
        b=baselines([view(r) for r in self.rs if r["split"] in ("train","dev")])
        for variant in ("no_foil","with_foil","redacted_word_nb"):
            self.assertEqual(b["target_case"][variant]["correct"],576)
            # lexical may not reach mode but cannot exceed it.
            self.assertLessEqual(b["scalar"][variant]["correct"],3456)
        self.assertEqual(b["scalar"]["with_foil"]["correct"],3456)
if __name__=="__main__":unittest.main()
