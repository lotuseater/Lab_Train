import unittest
from collections import Counter
from itertools import product
from pathlib import Path
from build import rows,load,possible,label,COMP,encode,ROOT
from inverse_check import inverse
from score import score
import re

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=rows()
        cls.idx={(r["group_id"],r["language"],r["current"],r["other"],r["direct"],r["target"]):r for r in cls.rs}

    def test_quantifier_semantics(self):
        self.assertEqual(possible("all","none","unknown"),0)
        self.assertEqual(possible("notall","none","unknown"),0b10001)
        self.assertEqual(possible("some","all","yes"),0b10001000)
        self.assertEqual(label(possible("some","none","unknown"),0),"yes")
        self.assertEqual(label(possible("notall","all","unknown"),0),"no")
        self.assertEqual(label(possible("some","some","unknown"),0),"unknown")
        self.assertEqual(label(possible("none","all","unknown"),0),"inconsistent")

    def test_inverse_all(self):
        for r in self.rs:
            self.assertEqual(inverse(r["prompt"]),(r["label"],r["world_mask"],COMP[r["current"]],r["current"],r["other"],r["direct"],r["target"]))

    def test_splits(self):
        stories,forms=load()
        sets={s:{k:set() for k in ("group","template","sources","labels","context")} for s in ("train","dev","test")}
        for (_,lang),r in stories.items():
            st=sets[r["split"]]
            st["group"].add(r["gid"]);st["template"].add(r["fid"])
            st["sources"].update((lang,r[k]) for k in ("a","ag","b","c","r"))
            st["labels"].update((lang,x) for x in r["labels"])
            st["context"].add(r["context"])
        for i,s in enumerate(sets):
            for t in list(sets)[i+1:]:
                for k in sets[s]:self.assertFalse(sets[s][k]&sets[t][k],(s,t,k))
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":2304,"dev":1152,"test":1152})
        self.assertEqual(len(set(r["prompt"] for r in self.rs)),4608)

    def test_translation_and_twins(self):
        for (g,l,a,b,c,t),r in self.idx.items():
            other=self.idx[g,"en" if l=="uk" else "uk",a,b,c,t]
            self.assertEqual(r["world_mask"],other["world_mask"])
            twin=self.idx[g,l,COMP[a],b,c,t]
            self.assertEqual(Counter(re.findall(r"\w+",r["prompt"].casefold())),Counter(re.findall(r"\w+",twin["prompt"].casefold())))
            self.assertEqual(len(r["prompt"].encode()),len(twin["prompt"].encode()))

    def test_scope_time_mutations(self):
        r=self.idx["q01","en","some","none","unknown",0]
        self.assertEqual(r["label"],"yes")
        bad=r["prompt"].replace("‘Linden’ / ‘Maple’","‘Linden’ / ‘Ash’",1)
        with self.assertRaises(AssertionError):inverse(bad)
        with self.assertRaises(AssertionError):inverse(r["prompt"].replace("11:00","09:00"))
        twin=self.idx["q01","en","none","none","unknown",0]
        self.assertEqual(inverse(twin["prompt"])[0],"no")
        self.assertNotEqual(inverse(twin["prompt"])[0],r["label"])

    def test_score(self):
        rs=[r for r in self.rs if r["split"]=="test"]
        p={r["id"]:r["answer"] for r in rs}
        s=score(rs,p)["counts"]
        self.assertEqual(s["row"],[1152,1152])
        self.assertEqual(s["translation_pair"],[576,576])
        self.assertGreater(s["changed_pair"][1],0)
        self.assertGreater(s["requires_both"][1],0)
        self.assertGreater(s["second_changed_pair"][1],0)
        p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(rs,p)

    def test_reproducible_files(self):
        for s,l in product(("train","dev","test"),("uk","en")):
            rr=[r for r in self.rs if r["split"]==s and r["language"]==l]
            self.assertEqual((ROOT/f"{s}.{l}.jsonl.gz").read_bytes(),encode(rr))

if __name__=="__main__":unittest.main()
