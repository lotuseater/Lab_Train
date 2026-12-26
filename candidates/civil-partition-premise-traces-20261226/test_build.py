import unittest
from collections import Counter,defaultdict
from build import *
from inverse import inverse,oracle,wheel
from score import evaluate,parse
from audit import predict
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=[r for s in SPLITS for r in read_split(s)];cls.dev=[r for r in cls.rs if r["split"]=="dev"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":13824,"dev":6912,"test":6912})
        self.assertEqual(len({r["id"] for r in self.rs}),27648);self.assertEqual(len({r["prompt"] for r in self.rs}),27648)
    def test_disjoint(self):
        st,_=load()
        for get in (lambda x:(x["group"],),lambda x:(x["form"],),lambda x:x["names"]):
            ss=[{v for x in st.values() if x["split"]==s for v in get(x)} for s in SPLITS]
            for i in range(3):
                for j in range(i):self.assertFalse(ss[i]&ss[j])
    def test_inverse(self):
        for r in self.rs:
            z=inverse(r["prompt"]);self.assertTrue(all(r[k]==v for k,v in z.items()))
            key=(r["group_id"],r["language"],*r["signs"],r["model"],r["reliability"],r["copy"])
            self.assertEqual(r["id"],"cppt-"+hashlib.sha256(json.dumps(key,separators=(",",":")).encode()).hexdigest())
    def test_all_models_signs(self):
        cells=defaultdict(set)
        for r in self.rs:cells[tuple(r[k] for k in ("group_id","language","model","reliability","copy"))].add(tuple(r["signs"]))
        self.assertEqual(len(cells),1024)
        self.assertTrue(all(x==set(product((None,0,1),repeat=3)) for x in cells.values()))
    def test_oracle(self):
        for signs,ms,r in product(product((None,0,1),repeat=3),MODELS,ACCURACIES):
            self.assertEqual(reference(signs,ms,r),oracle(signs,ms,r))
        self.assertEqual(reference((None,None,None),PARTS,F(3,4)),"none none 3/4 1/2 1/2")
        self.assertEqual(reference((1,1,None),("A|B|C","AB|C"),F(3,4)),"A+,B+ AB;A|B 3/4 21/26 9/10")
    def test_induced_collapse(self):
        self.assertEqual(induced(PARTS,"A"),("A",));self.assertEqual(induced(PARTS,"AB"),("AB","A|B"))
    def test_determinism(self):
        chunks=defaultdict(list)
        for r in rows():chunks[r["split"],r["group_id"],r["language"]].append(r)
        for (s,g,l),rs in chunks.items():self.assertEqual((ROOT/f"{s}.{g}.{l}.jsonl.gz").read_bytes(),encode(rs))
    def test_gold(self):
        x=evaluate(self.dev,{r["id"]:r["answer"] for r in self.dev})
        self.assertEqual(x["counts"]["all"]["joint"],6912)
        for k,v in x["pairs"].items():self.assertEqual(v["pairs"],v["endpoint_delta_correct"])
    def test_copy_invariant(self):
        x=evaluate(self.dev,{r["id"]:r["answer"] for r in self.dev})
        self.assertEqual(x["pairs"]["copy:bounds_invariant"]["pairs"],3456)
    def test_wrong_trace(self):
        x=evaluate(self.dev,{r["id"]:predict(r,"wrong_model_gold_bounds") for r in self.dev})["counts"]["all"]
        self.assertEqual(x["bounds_correct"],6912);self.assertLess(x["joint"],6912);self.assertGreater(x["trace_wrong_bounds_correct"],0)
    def test_invalid(self):
        self.assertIsNone(parse("D+ D 3/4 1/2 1/2")[0])
        self.assertIsNone(parse("A+ AB 3/4 1/2 1/2")[1])
        self.assertIsNone(parse("A+ A 3/4 2/4 1/2")[3])
        self.assertIsNone(parse("A+ A 3/4 3/4 1/4")[4])
    def test_coverage(self):
        p={r["id"]:r["answer"] for r in self.dev};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):evaluate(self.dev,p)
if __name__=="__main__":unittest.main()
