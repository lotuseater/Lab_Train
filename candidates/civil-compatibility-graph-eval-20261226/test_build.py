import unittest, json, gzip, tempfile
from collections import Counter
from pathlib import Path
from build import *
from graphs import canonical
from select_graphs import generate
from score import score,normalized,read_predictions
from inverse_check import inverse
from controls import controls
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=rows();cls.test=[r for r in cls.rs if r["split"]=="test"]
        cls.by={(r["group"],r["graph"],r["variant"],r["language"],r["task"]):r for r in cls.rs}
    def test_counts(self):
        self.assertEqual(len(self.rs),1536)
        self.assertEqual(len({r["id"] for r in self.rs}),1536)
        self.assertEqual(len({r["prompt"] for r in self.rs}),1536)
        self.assertEqual(Counter(r["split"] for r in self.rs),{"dev":768,"test":768})
        self.assertEqual(Counter(r["domain"] for r in self.test),{"science":384,"civil":384})
        self.assertEqual(len({r["world"] for r in self.test}),128)
        self.assertFalse(list(ROOT.glob("train*")))
    def test_topologies_and_isolation(self):
        allcases=cases();keys={}
        for split in ("dev","test"):
            keys[split]=[canonical(decode(g),tuple(s["sizes"])) for s in allcases if s["split"]==split for g in s["graphs"]]
        self.assertEqual(len(set(keys["dev"]+keys["test"])),32)
        self.assertFalse(set(keys["dev"])&set(keys["test"]))
        for lang in LANGS:
            a,b=({v for s in allcases if s["split"]==sp for v in s[lang]} for sp in ("dev","test"))
            self.assertFalse(a&b)
        a,b=({v for s in allcases if s["split"]==sp for v in s["codes"]+[s["fixed"]]} for sp in ("dev","test"))
        self.assertFalse(a&b)
        self.assertEqual(json.loads(json.dumps(generate())),json.loads((ROOT/"graphs.json").read_text()))
        self.assertEqual(sum(s["split"]=="test" and s["sizes"]==[2,2,2] for s in allcases),4)
    def test_twins(self):
        for s in cases():
            a,b=map(decode,s["graphs"])
            self.assertEqual([len(x) for x in a],[len(x) for x in b])
            self.assertEqual([i for i,(x,y) in enumerate(zip(a,b)) if x!=y],[s["changed_relation"]])
            self.assertNotEqual(solutions(s,0,"base"),solutions(s,1,"base"))
            self.assertEqual(len(solutions(s,0,"base"))==len(solutions(s,1,"base")),s["condition"]=="same")
            if s["kind"]=="switch":
                for x,y in zip(a,b):
                    for i in range(2):self.assertEqual(Counter(p[i] for p in x),Counter(p[i] for p in y))
            for v,l,t in product(VARIANTS,LANGS,TASKS):
                a0,b0=(self.by[s["id"],g,v,l,t] for g in range(2))
                diffs=[i for i,(x,y) in enumerate(zip(a0["prompt"].splitlines(),b0["prompt"].splitlines())) if x!=y]
                self.assertEqual(len(diffs),1);self.assertIn(diffs[0],range(5,8))
    def test_inverse_and_bilingual(self):
        for r in self.rs:
            self.assertEqual(normalized(r,inverse(r)),normalized(r,r["gold"]))
            s=self.by[r["group"],r["graph"],r["variant"],"en" if r["language"]=="uk" else "uk",r["task"]]
            self.assertEqual(s["gold"],r["gold"])
    def test_local_updates_and_tasks(self):
        for s in cases():
            for g,l,t in product(range(2),LANGS,TASKS):
                r=self.by[s["id"],g,"base",l,t]
                for v in VARIANTS[1:]:
                    x=self.by[s["id"],g,v,l,t]
                    self.assertEqual([i for i,(a,b) in enumerate(zip(r["prompt"].splitlines(),x["prompt"].splitlines())) if a!=b],[9])
                    if v=="guess":self.assertEqual(r["gold"],x["gold"])
            for g,v,l in product(range(2),VARIANTS,LANGS):
                self.assertEqual(len({self.by[s["id"],g,v,l,t]["prompt"].rsplit("\n",1)[0] for t in TASKS}),1)
    def test_graph_mutation(self):
        for s in cases():
            for l in LANGS:
                a,b=(self.by[s["id"],g,"base",l,"alternatives"] for g in range(2))
                x=dict(a);lines=a["prompt"].splitlines();target=b["prompt"].splitlines()
                k=next(i for i in range(5,8) if lines[i]!=target[i]);lines[k]=target[k];x["prompt"]="\n".join(lines)
                self.assertEqual(inverse(x),b["gold"])
                self.assertNotEqual(inverse(x),a["gold"])
    def test_empty_and_repeats(self):
        r=[r for r in self.rs if r["task"]=="alternatives"]
        self.assertTrue(any(not x["gold"] for x in r))
        self.assertTrue(any(len(set(p))<3 for x in r for p in x["gold"]))
        self.assertTrue(any(len(x["gold"])>=7 for x in r))
        for s in cases():
            for g,v in product(range(2),VARIANTS):
                p=solutions(s,g,v);ct=answer(p,s["fixed"],"certain")
                if not p:self.assertEqual(ct,{"status":"inconsistent","fixed":s["fixed"],"1":None,"2":None,"3":None})
    def test_gzip(self):
        prev={p:p.read_bytes() for p in ROOT.glob("*.gz")};build()
        for p,v in prev.items():
            self.assertEqual(p.read_bytes(),v)
            self.assertEqual([json.loads(x) for x in gzip.decompress(v).decode().splitlines()],[r for r in self.rs if r["split"]==p.name.split(".")[0]])
    def test_controls(self):
        d=controls(self.test)
        self.assertEqual(d["gold"]["overall"]["correct"],768)
        self.assertEqual(d["gold"]["all6"],[128,128])
        for k in d:
            if k!="gold":
                self.assertLess(d[k]["overall"]["correct"],768)
                self.assertEqual(d[k]["coherence_three"],[256,256])
        self.assertLess(d["ignore_graph_change"]["graph_pairs"]["changed"][0],d["ignore_graph_change"]["graph_pairs"]["changed"][1])
    def test_paired(self):
        from compare import compare
        from controls import predictions
        a=predictions(self.test,"gold");b=predictions(self.test,"ignore_graph_change")
        d=compare(self.test,a,b)
        self.assertEqual(d["overall"]["regressed"],238)
        self.assertEqual(d["complete_worlds"]["regressed"],51)
        with self.assertRaises(ValueError):compare(self.test,{},b)
    def test_schema(self):
        r=next(x for x in self.test if x["task"]=="alternatives" and x["gold"])
        self.assertEqual(normalized(r,[]),())
        for bad in (r["gold"]*2,[["bad","bad","bad"]],"[]"):
            with self.assertRaises(ValueError):normalized(r,bad)
        self.assertEqual(normalized(r,r["gold"]),normalized(r,list(reversed(r["gold"]))))
        self.assertEqual(score(self.test,{})["overall"]["correct"],0)
        with self.assertRaises(ValueError):score(self.test,{"unknown":[]})
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x"
            for s in ('{"id":"x","answer":[],"answer":[]}','{"id":"x","answer":[]}\n{"id":"x","answer":[]}'):
                p.write_text(s)
                with self.assertRaises(ValueError):read_predictions(p)
if __name__=="__main__":unittest.main()
