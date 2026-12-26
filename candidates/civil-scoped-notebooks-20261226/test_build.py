import unittest
from collections import Counter
from itertools import product
import re
from build import rows,load,selected,answer,encode,ROOT
from inverse_check import inverse
from score import score,key,canonical,FIELDS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=rows();cls.index={key(r):r for r in cls.rs}
    def test_inverse_all(self):
        for r in self.rs:
            self.assertTrue(all(r[k]==v for k,v in inverse(r["prompt"]).items()))
    def test_scope_and_time(self):
        v=(2,3,4,5,8)
        self.assertEqual(selected(v,0,0,"replace",0,"early"),(2,3))
        self.assertEqual(selected(v,0,0,"replace",0,"current"),(8,3))
        self.assertEqual(selected(v,0,0,"replace",1,"current"),(4,5))
        self.assertEqual(selected(v,0,1,"withdraw",0,"current"),(2,None))
        self.assertEqual(answer("compute","mul",(2,None)),"?")
    def test_split_disjoint(self):
        ss,forms=load();by={s:{k:set() for k in ("group","template","name","title","context")} for s in ("train","dev","test")}
        for (g,l),x in ss.items():
            d=by[x["split"]];d["group"].add(g);d["template"].add(x["fid"]);d["context"].add(x["context"])
            d["name"].update((l,n) for names in x["names"] for n in names)
            d["title"].update((l,n) for n in x["titles"])
        for a,b in (("train","dev"),("train","test"),("dev","test")):
            for k in by[a]:self.assertFalse(by[a][k]&by[b][k],(a,b,k))
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":6144,"dev":3072,"test":3072})
    def test_owner_scope_multiset(self):
        for r in self.rs:
            k=list(key(r))
            for name in ("owner","scope"):
                j=FIELDS.index(name);kk=k.copy();kk[j]=1-kk[j];t=self.index[tuple(kk)]
                self.assertEqual(Counter(re.findall(r"\w+|[^\w\s]",r["prompt"])),Counter(re.findall(r"\w+|[^\w\s]",t["prompt"])))
                self.assertEqual(len(r["prompt"].encode()),len(t["prompt"].encode()))
    def test_translation_and_copy(self):
        for r in self.rs:
            for name,value in (("language","en" if r["language"]=="uk" else "uk"),("copy",not r["copy"])):
                k=list(key(r));k[FIELDS.index(name)]=value;t=self.index[tuple(k)]
                self.assertEqual(r["selected"],t["selected"]);self.assertEqual(r["answer"],t["answer"])
    def test_mutations(self):
        r=next(r for r in self.rs if r["copy"] and r["language"]=="en")
        with self.assertRaises(ValueError):inverse(r["prompt"].replace("Signed correction","Unapproved draft"))
        with self.assertRaises(ValueError):inverse(r["prompt"].replace("09:00. ", "08:00. ",1) if "09:00. " in r["prompt"] else r["prompt"].replace("09:00","08:00",2))
    def test_exact_score_and_parse(self):
        self.assertEqual(canonical("select","? -3"),(None,-3))
        self.assertEqual(canonical("compute","?"),(None,))
        self.assertIsNone(canonical("select","P=1 Q=2"))
        self.assertIsNone(canonical("compute","5 because"))
        rs=[r for r in self.rs if r["split"]=="test"]
        p={r["id"]:r["answer"] for r in rs};s=score(rs,p)["counts"]
        self.assertEqual(s["rows"],[3072,3072]);self.assertEqual(s["joint_selection_compute"],[1536,1536])
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(rs,p)
    def test_reproduction(self):
        for s,l in product(("train","dev","test"),("en","uk")):
            rr=[r for r in self.rs if r["split"]==s and r["language"]==l]
            self.assertEqual(encode(rr),(ROOT/f"{s}.{l}.jsonl.gz").read_bytes())
if __name__=="__main__":unittest.main()
