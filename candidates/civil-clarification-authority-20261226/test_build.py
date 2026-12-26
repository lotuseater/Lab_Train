from build import *
from inverse_check import check
from score import score,gold as fields,sets,normalize,readpred
from copy import deepcopy
import tempfile,unittest
class CivilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.st,cls.fs=load();cls.test=[r for r in cls.rows if r["split"]=="test"]
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":3456,"dev":1728,"test":1728})
        self.assertEqual(len({r["id"] for r in self.rows}),6912)
        self.assertEqual(len({norm(r["prompt"]) for r in self.rows}),6912)
        self.assertEqual(len({r["family_id"] for r in self.rows}),288)
        self.assertEqual(len({r["world_id"] for r in self.rows}),1728)
    def test_split_isolation(self):
        for k in ("group_id","family_id","world_id","form"):
            d=defaultdict(set)
            for r in self.rows:d[r[k]].add(r["split"])
            self.assertTrue(all(len(x)==1 for x in d.values()),k)
        d=defaultdict(set)
        for (_,l),s in self.st.items():
            for v in (*s["names"].values(),*s["codes"].values(),*s["claims"].values(),s["context"],s["principle"]):d[l,norm(v)].add(s["split"])
        for (_,l),f in self.fs.items():
            for k,v in f.items():
                if k!="split":d[l,norm(v)].add(f["split"])
        self.assertTrue(all(len(x)==1 for x in d.values()))
    def test_inverse_all(self):
        self.assertTrue(all(check(r,self.st[r["group_id"],r["language"]],self.fs[r["form"],r["language"]]) for r in self.rows))
    def test_locality(self):
        ps=sets(self.rows)
        for k in ("scope_xy","scope_xu","scope_yu","guess"):
            for a,b in ps[k]:
                dif={i for i,(x,y) in enumerate(zip(a["prompt"].splitlines(),b["prompt"].splitlines())) if x!=y}
                self.assertEqual(dif,{5} if k=="guess" else {6})
                if k=="guess":self.assertEqual(fields(a),fields(b))
                else:self.assertNotEqual(fields(a),fields(b))
        for k in ("wording","language","all4"):
            self.assertTrue(all(all(fields(x)==fields(p[0]) for x in p) for p in ps[k]))
    def test_bag_matching(self):
        ps=sets(self.rows)
        for k in ("resolved_cube","unknown_pair"):
            for p in ps[k]:
                for n in range(1,5):
                    base=ngrams(p[0]["prompt"],n)
                    self.assertTrue(all(ngrams(r["prompt"],n)==base for r in p))
                self.assertTrue(all(Counter(r["prompt"])==Counter(p[0]["prompt"]) for r in p))
                self.assertTrue(all(len(r["prompt"].encode())==len(p[0]["prompt"].encode()) for r in p))
    def test_joint_semantics(self):
        for a,bx,by in product(POL,SIGNS,SIGNS):
            u=gold(a,bx,by,"U");x=gold(a,bx,by,"X");y=gold(a,bx,by,"Y")
            self.assertEqual(u["alternatives"]["X"],x["certain"]);self.assertEqual(u["alternatives"]["Y"],y["certain"])
            self.assertEqual(normalize(u),u)
            self.assertEqual(normalize(x),x);self.assertEqual(normalize(y),y)
        u=gold("p","u","n","U")
        self.assertEqual(u["certain"]["X"]["label"],"unknown")
        self.assertEqual(u["alternatives"]["Y"]["Y"]["label"],"conflicting")
        self.assertEqual(u["alternatives"]["X"]["Y"]["label"],"refuted")
    def test_gold_score(self):
        s=score(self.test,{r["id"]:fields(r) for r in self.test})
        self.assertEqual(s["overall"]["full"],1728)
        for k,n in (("resolved_cube",288),("unknown_pair",288),("all6",288),("scope_xy",576),("guess",864),("all4",432)):
            self.assertEqual(s["contrasts"][k]["all_full"],n)
    def test_wrong_guess(self):
        s=score(self.test,{r["id"]:gold(r["a_sign"],*r["b_signs"],r["guess"]) for r in self.test})
        self.assertEqual(s["overall"]["full"],576)
        self.assertEqual(s["contrasts"]["guess"]["all_full"],0)
        s=score(self.test,{r["id"]:gold(r["a_sign"],*r["b_signs"],"U") for r in self.test})
        self.assertEqual(s["overall"]["full"],576)
        self.assertEqual(s["contrasts"]["resolved_cube"]["all_full"],0)
    def test_invalid(self):
        g=gold("p","u","u","U");bad=deepcopy(g);bad["alternatives"]["X"]["Y"]={"label":"supported","for_roots":["A"],"against_roots":[]}
        with self.assertRaises(ValueError):normalize(bad)
        bad=deepcopy(g);bad["alternatives"].pop("Y")
        with self.assertRaises(ValueError):normalize(bad)
        bad=deepcopy(g);bad["certain"]["X"]=bad["alternatives"]["X"]["X"]
        with self.assertRaises(ValueError):normalize(bad)
        self.assertEqual(score(self.test,{})["overall"]["present"],0)
        with self.assertRaises(ValueError):score(self.test,{"bad":g})
    def test_inverse_mutations(self):
        r=self.rows[0];st=self.st[r["group_id"],r["language"]];f=self.fs[r["form"],r["language"]]
        for k,v in (("scope","Y"),("guess","Y"),("a_sign","n")):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),st,f)
        ls=r["prompt"].splitlines();ls[6]=ls[5]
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
