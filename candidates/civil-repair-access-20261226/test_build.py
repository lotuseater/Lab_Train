import unittest
from collections import Counter
from itertools import product
import re,unicodedata
from build import rows,load,encode,ROOT
from inverse_check import inverse
from score import score,key,canonical,FIELDS,TASKS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=rows();cls.idx={key(r):r for r in cls.rs}
    def twin(self,r,axis,val):
        k=list(key(r));k[FIELDS.index(axis)]=val;return self.idx[tuple(k)]
    def test_inverse_all(self):
        for r in self.rs:
            self.assertTrue(all(r[k]==v for k,v in inverse(r["prompt"]).items()))
    def test_mutations(self):
        r=next(r for r in self.rs if r["copy"] and r["a"]!=2)
        p=r["prompt"];ls=p.splitlines();j=next(j for j,x in enumerate(ls) if x.startswith("12:00"))
        bad=ls.copy();bad[j]+=" drift"
        for changed in ("\n".join(bad),p.replace("10:00","10:01",1),p.replace("09:00","08:00",1)):
            with self.assertRaises(ValueError):inverse(changed)
    def test_split_disjoint(self):
        stories,forms=load();by={s:{k:set() for k in ("name","source","group","template","context")} for s in ("train","dev","test")}
        for (gid,l),v in stories.items():
            m=by[v["split"]]
            m["name"].update((l,n) for names in v["names"] for n in names)
            m["source"].update((l,n) for n in v["sources"])
            m["group"].add(gid);m["context"].add(v["context"]);m["template"].add(v["form"])
        for a,b in (("train","dev"),("train","test"),("dev","test")):
            for k in by[a]:self.assertFalse(by[a][k]&by[b][k],(k,a,b))
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":4608,"dev":2304,"test":2304})
    def test_multiset(self):
        for r in self.rs:
            for axis in ("role","booking","attr","target"):
                t=self.twin(r,axis,1-r[axis])
                tokenize=lambda s:Counter(re.findall(r"\w+|[^\w\s]",s))
                self.assertEqual(tokenize(r["prompt"]),tokenize(t["prompt"]),(r["id"],axis))
                self.assertEqual(len(r["prompt"].encode()),len(t["prompt"].encode()))
    def test_independence(self):
        for r in self.rs:
            for axis in ("role","booking","attr","copy"):
                t=self.twin(r,axis,not r[axis] if axis=="copy" else 1-r[axis])
                self.assertEqual(r["label"],t["label"])
                self.assertEqual(r["duty"]!=t["duty"],axis=="role")
                self.assertEqual(r["access"]!=t["access"],axis=="booking")
            for axis in ("a","b"):
                for sign in range(3):
                    t=self.twin(r,axis,sign);self.assertEqual((r["duty"],r["access"]),(t["duty"],t["access"]))
    def test_translation(self):
        for r in self.rs:
            t=self.twin(r,"language","uk" if r["language"]=="en" else "en")
            self.assertEqual((r["label"],r["duty"],r["access"]), (t["label"],t["duty"],t["access"]))
            self.assertEqual(canonical(r["language"],r["answer"]),canonical(t["language"],t["answer"]))
    def test_score(self):
        rs=[r for r in self.rs if r["split"]=="test"];p={r["id"]:r["answer"] for r in rs}
        s=score(rs,p)["counts"];self.assertEqual(s["joint"],[2304,2304])
        self.assertEqual(s["settled_direction"],[1536,1536]);self.assertEqual(s["open_recall"],[256,256]);self.assertEqual(s["conflict_recall"],[512,512])
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(rs,p)
        self.assertEqual(canonical("uk","невідомо так ні"),("open",True,False))
        self.assertEqual(canonical("uk","unknown так ні"),(None,True,False))
        self.assertEqual(canonical("en","unknown yes no extra"),(None,None,None))
    def test_reproduce(self):
        for s,l in product(("train","dev","test"),("en","uk")):
            self.assertEqual(encode([r for r in self.rs if (r["split"],r["language"])==(s,l)]),(ROOT/f"{s}.{l}.jsonl.gz").read_bytes())
if __name__=="__main__":unittest.main()
