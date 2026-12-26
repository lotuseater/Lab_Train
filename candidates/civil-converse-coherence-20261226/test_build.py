from build import *
from inverse_check import check
from score import score,gold as fields,pairs,normalize,readpred
import tempfile,unittest
class CivilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.ss,cls.fs=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":3456,"dev":1728,"test":1728})
        self.assertEqual(len({r["id"] for r in self.rows}),6912)
        self.assertEqual(len({norm(r["prompt"]) for r in self.rows}),6912)
        self.assertEqual(len({r["world_id"] for r in self.rows}),576)
        self.assertEqual(len({r["case_id"] for r in self.rows}),1152)
    def test_split(self):
        for k in ("group_id","world_id","case_id","relation"):
            d=defaultdict(set)
            for r in self.rows:d[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in d.values()),k)
        d=defaultdict(set)
        for (_,l),s in self.ss.items():
            for x in s["names"].values():
                for v in x.values():d[l,norm(v)].add(s["split"])
            for v in (*s["observers"].values(),*s["claims"].values(),s["context"],s["principle"]):d[l,norm(v)].add(s["split"])
        for (s,l),f in self.fs.items():
            for v in f.values():d[l,norm(v)].add(s)
        self.assertTrue(all(len(x)==1 for x in d.values()))
    def test_inverse_all(self):
        self.assertTrue(all(check(r,self.ss[r["group_id"],r["language"]],self.fs[r["split"],r["language"]]) for r in self.rows))
    def test_locality(self):
        ps=pairs(self.rows)
        for k in ("active_converse","active_passive","converse_passive","query_reverse","A_direction","B_direction","A_sign_pn","A_sign_pu","A_sign_nu","B_sign_pn","B_sign_pu","B_sign_nu"):
            for a,b in ps[k]:
                dif={i for i,(x,y) in enumerate(zip(a["prompt"].splitlines(),b["prompt"].splitlines())) if x!=y}
                want={2} if k.startswith("A_") else {3} if k.startswith("B_") else {4}
                self.assertEqual(dif,want)
                if k in ("active_converse","active_passive","converse_passive"):self.assertEqual(fields(a),fields(b))
                if k=="query_reverse":self.assertNotEqual(fields(a),fields(b))
        for k in ("language","all3","all6"):
            self.assertTrue(all(all(fields(x)==fields(p[0]) for x in p) for p in ps[k]))
    def test_semantics(self):
        for da,sa,db,sb,qd in product(DIRS,SIGNS,DIRS,SIGNS,DIRS):
            g=gold(da,sa,db,sb,qd);self.assertEqual(g,normalize(g))
            self.assertEqual("A" in g["for_roots"],(da,sa)==(qd,"p"))
            self.assertEqual("A" in g["against_roots"],(da,sa)==(qd,"n"))
            self.assertEqual("B" in g["for_roots"],(db,sb)==(qd,"p"))
            self.assertEqual("B" in g["against_roots"],(db,sb)==(qd,"n"))
        self.assertEqual(gold("XY","p","YX","u","YX")["label"],"unknown")
        self.assertEqual(gold("XY","p","YX","p","XY")["label"],"supported")
        self.assertEqual(gold("XY","p","YX","p","YX")["label"],"supported")
        self.assertEqual(gold("XY","p","XY","n","XY")["label"],"conflicting")
    def test_gold(self):
        s=score(self.test,{r["id"]:fields(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1728);self.assertEqual(s["coherence"]["world12"],[144,144])
        for k,n in (("all12",144),("all6",288),("all3",576),("query_reverse",864),("language",864),("A_direction",864),("A_sign_pn",576)):
            self.assertEqual(s["contrasts"][k]["all_full"],n)
    def control(self,converse_only):
        p={}
        for r in self.test:
            q=r["query_direction"]
            if not converse_only or r["query_view"]=="converse":q=q[::-1]
            p[r["id"]]=gold(*[v for ds in zip(r["source_directions"],r["source_signs"]) for v in ds],q)
        return score(self.test,p)
    def test_coherence_not_accuracy(self):
        s=self.control(False)
        self.assertEqual(s["overall"]["full"],0);self.assertEqual(s["coherence"]["world12"],[144,144])
        s=self.control(True)
        self.assertEqual(s["overall"]["full"],1152);self.assertEqual(s["coherence"]["world12"],[0,144])
        self.assertEqual(s["contrasts"]["all6"]["all_full"],0)
    def test_invalid(self):
        g=fields(self.rows[0])
        for bad in (dict(g,recipient=g["actor"]),dict(g,for_roots=["C"]),dict(g,for_roots=["A"],against_roots=["A"]),dict(g,label="unknown")):
            with self.assertRaises(ValueError):normalize(bad)
        self.assertEqual(score(self.test,{})["overall"]["present"],0)
        with self.assertRaises(ValueError):score(self.test,{"bad":g})
    def test_inverse_mutations(self):
        r=self.rows[0];st=self.ss[r["group_id"],r["language"]];f=self.fs[r["split"],r["language"]]
        for k,v in (("actor","Y"),("source_directions",["YX","XY"]),("source_signs",["n","p"]),("query_view","passive")):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),st,f)
        ls=r["prompt"].splitlines();ls[2]=ls[3]
        with self.assertRaises(ValueError):check(dict(r,prompt="\n".join(ls)),st,f)
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad"
            for x in ('{"id":"x","id":"y"}','{"id":"x"}\n{"id":"x"}'):
                p.write_text(x)
                with self.assertRaises(ValueError):readpred(p)
    def test_gzip_regeneration(self):
        files=[ROOT/f"{s}.{l}.jsonl.gz" for s,l in product(SPLITS,LANGS)]
        before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in files];write(self.rows)
        self.assertEqual(before,[hashlib.sha256(p.read_bytes()).hexdigest() for p in files])
        self.assertEqual({r["id"]:r for r in self.rows},{r["id"]:r for s in SPLITS for r in readrows(s)})
if __name__=="__main__":unittest.main()
