import unittest,json,gzip,tempfile
from pathlib import Path
from collections import Counter
from build import *
from graph import canonical
from select_graphs import generate
from inverse_check import inverse
from score import normalized,score,rename_value,read_predictions
from controls import controls
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rs=rows();cls.test=[r for r in cls.rs if r["split"]=="test"]
        cls.by={(r["group"],r["graph"],r["renamed"],r["language"],r["task"]):r for r in cls.rs}
    def test_counts(self):
        self.assertEqual(len(self.rs),640)
        self.assertEqual(len({r["prompt"] for r in self.rs}),640)
        self.assertEqual(len({r["id"] for r in self.rs}),640)
        self.assertEqual(Counter(r["split"] for r in self.rs),{"dev":320,"test":320})
        self.assertEqual(Counter(r["domain"] for r in self.test),{"science":160,"civil":160})
        self.assertEqual(len({r["world"] for r in self.test}),16)
        self.assertFalse(list(ROOT.glob("train*")))
    def test_topology_and_graph_twins(self):
        ss=cases()
        keys=[canonical(graph(s,g),s["n"]) for s in ss for g in (0,1)]
        self.assertEqual(len(set(keys)),32)
        self.assertEqual(json.loads(json.dumps(generate())),json.loads((ROOT/"graphs.json").read_text()))
        for s in ss:
            a,b=graph(s,0),graph(s,1)
            self.assertEqual(len(a),len(b));self.assertNotEqual(solutions(s,0),solutions(s,1))
            self.assertEqual(len(solutions(s,0))==len(solutions(s,1)),s["card"]=="same")
            if s["kind"]=="switch":
                for i in (0,1):self.assertEqual(Counter(x[i] for x in a),Counter(x[i] for x in b))
            for g in (0,1):
                p=paths(graph(s,g),s["n"]);anchor=tuple(s["anchor"])
                self.assertTrue(any(anchor in edges(x) for x in p))
                self.assertTrue(any(anchor[::-1] in edges(x) for x in p))
                self.assertTrue(all(anchor in edges(x) for x in solutions(s,g)))
            for r,l,t in product(range(2),LANGS,TASKS):
                x,y=(self.by[s["id"],g,r,l,t] for g in range(2))
                self.assertEqual([i for i,(a,b) in enumerate(zip(x["prompt"].splitlines(),y["prompt"].splitlines())) if a!=b],[3])
        self.assertEqual(sum(s["split"]=="test" and s["n"]==4 for s in ss),4)
        a,b=({x for s in ss if s["split"]==sp for x in s["codes"]} for sp in ("dev","test"))
        self.assertFalse(a&b)
        for l in LANGS:
            a,b=({s[l] for s in ss if s["split"]==sp} for sp in ("dev","test"))
            self.assertFalse(a&b)
    def test_inverse_and_language(self):
        for r in self.rs:
            self.assertEqual(normalized(r,r["gold"]),normalized(r,inverse(r)))
            s=self.by[r["group"],r["graph"],r["renamed"],"en" if r["language"]=="uk" else "uk",r["task"]]
            self.assertEqual(r["gold"],s["gold"])
    def test_rename_locality_equivariance(self):
        import re
        for s in cases():
            m=dict(zip(names(s,0),names(s,1)))
            self.assertTrue(all(k!=v for k,v in m.items()))
            for g,l,t in product(range(2),LANGS,TASKS):
                a,b=(self.by[s["id"],g,r,l,t] for r in range(2))
                self.assertEqual(re.sub(r"[A-Z][0-9]{2}",lambda x:m[x.group()],a["prompt"]),b["prompt"])
                self.assertEqual(rename_value(a,normalized(a,a["gold"])),normalized(b,b["gold"]))
    def test_query_only(self):
        for s in cases():
            for g,r,l in product(range(2),range(2),LANGS):
                a,b=(self.by[s["id"],g,r,l,t] for t in ("query_forward","query_reverse"))
                self.assertEqual(a["prompt"].rsplit("\n",1)[0],b["prompt"].rsplit("\n",1)[0])
                self.assertNotEqual(a["prompt"],b["prompt"])
            self.assertTrue(any(status(solutions(s,g),tuple(s["query"]))!=status(solutions(s,g),tuple(s["query"])[::-1]) for g in (0,1)))
            self.assertTrue(any(status(solutions(s,0),q)!=status(solutions(s,1),q) for q in (tuple(s["query"]),tuple(s["query"])[::-1])))
    def test_anchor_mutation(self):
        # Swap only authenticated relation labels. Graph permits both
        # orientations before observation, so the feasible set MUST change.
        import re
        for s in cases():
            for g,l in product(range(2),LANGS):
                r=dict(self.by[s["id"],g,0,l,"alternatives"]);p=r["prompt"].splitlines()
                a,b=re.findall(r"[A-Z][0-9]{2}",p[4])
                p[4]=re.sub(r"[A-Z][0-9]{2}",lambda m:b if m.group()==a else a,p[4]);r["prompt"]="\n".join(p)
                other=inverse(r);self.assertTrue(other);self.assertNotEqual(other,r["gold"])
    def test_graph_mutation(self):
        for s in cases():
            for l in LANGS:
                a,b=(self.by[s["id"],g,0,l,"alternatives"] for g in range(2))
                r=dict(a);lines=a["prompt"].splitlines();lines[3]=b["prompt"].splitlines()[3];r["prompt"]="\n".join(lines)
                self.assertEqual(inverse(r),b["gold"]);self.assertNotEqual(inverse(r),a["gold"])
    def test_gzip(self):
        before={p:p.read_bytes() for p in ROOT.glob("*.gz")};build()
        for p,x in before.items():
            self.assertEqual(p.read_bytes(),x)
            self.assertEqual([json.loads(l) for l in gzip.decompress(x).decode().splitlines()],[r for r in self.rs if r["split"]==p.name.split(".")[0]])
    def test_controls(self):
        d=controls(self.test)
        self.assertEqual(d["gold"]["all20"],[16,16])
        self.assertEqual(d["gold"]["grounded_coherence"],[64,64])
        self.assertEqual(d["global_reverse"]["task"]["anchor"]["correct"],0)
        self.assertEqual(d["global_reverse"]["internal_coherence"],[64,64])
        self.assertEqual(d["global_reverse"]["grounded_coherence"],[0,64])
        self.assertEqual(d["global_reverse"]["rename_equivariance"],[160,160])
        self.assertEqual(d["ignore_anchor"]["task"]["anchor"]["correct"],64)
        self.assertEqual(d["ignore_anchor"]["structural_valid_feasible_set"],[0,64])
        self.assertEqual(d["choose_one"]["grounded_coherence"],[64,64])
        self.assertLess(d["choose_one"]["all20"][0],16)
        self.assertEqual(d["ignore_graph_edit"]["graph_twins"]["changed"][0],0)
        self.assertLess(d["ignore_rename"]["rename_equivariance"][0],160)
    def test_paired(self):
        from compare import compare
        from controls import predictions
        a=predictions(self.test,"gold");b=predictions(self.test,"global_reverse")
        d=compare(self.test,a,b)
        self.assertEqual(d["overall"]["regressed"],280)
        self.assertEqual(d["complete_worlds"]["regressed"],16)
        self.assertEqual(d["internal_coherence"]["before"],d["internal_coherence"]["after"])
        self.assertEqual(d["grounded_coherence"]["after"],[0,64])
        with self.assertRaises(ValueError):compare(self.test,{},b)
    def test_schema(self):
        r=next(x for x in self.test if x["task"]=="alternatives")
        for bad in (r["gold"]*2,[["bad"]],"[]"):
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
