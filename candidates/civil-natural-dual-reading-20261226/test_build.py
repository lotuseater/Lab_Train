import json,tempfile,unittest
from pathlib import Path
from collections import Counter,defaultdict
from build import ROOT,SPLITS,STORIES,build,write,read,dumps
from score import norm,parse,pairs,score,compare
from audit import predictions
class Test(unittest.TestCase):
    def setUp(self):
        self.rows=list(build());self.keys=[k for p,k in self.rows if k["split"]=="dev"]
    def test_counts(self):
        self.assertEqual(len(self.rows),96)
        self.assertEqual(Counter(k["split"] for p,k in self.rows),{"dev":48,"test":48})
        self.assertEqual(Counter((k["split"],k["topic"]) for p,k in self.rows),{(s,t):16 for s in SPLITS for t in ("provenance","time","ethics")})
    def test_split_disjoint(self):
        for x in ("group","genre","setting"):
            a={k[x] for p,k in self.rows if k["split"]=="dev"};b={k[x] for p,k in self.rows if k["split"]=="test"}
            self.assertFalse(a&b)
        self.assertEqual(len({k["genre"] for p,k in self.rows}),12)
    def test_prompt_key_separation(self):
        self.assertTrue(all(set(p)=={"id","prompt"} for p,k in self.rows))
        self.assertEqual(len({p["id"] for p,k in self.rows}),96)
        self.assertEqual(len({norm(p["prompt"]) for p,k in self.rows}),96)
    def test_determinism(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d))
            for s in SPLITS:
                for name in (f"{s}.jsonl",f"{s}.key.ndjson"):
                    self.assertEqual((Path(d)/name).read_bytes(),(ROOT/name).read_bytes())
    def test_crossed_aliases(self):
        idx={(k["group"],k["language"],k["a"],k["b"]):k for p,k in self.rows}
        for (g,l,a,b),k in idx.items():
            x=pairs(k);A=pairs(idx[g,l,1-a,b]);B=pairs(idx[g,l,a,1-b])
            self.assertFalse(x["evidence"]&A["evidence"]);self.assertEqual(x["detail"],A["detail"])
            self.assertFalse(x["detail"]&B["detail"]);self.assertEqual(x["evidence"],B["evidence"])
    def test_four_variants_exact_single_clause(self):
        for g,(_,_,_,_,langs) in STORIES.items():
            for l,d in langs.items():
                self.assertEqual(len(d["a"]),2);self.assertEqual(len(d["b"]),2)
                for a in (0,1):
                    for b in (0,1):
                        q=next(p["prompt"] for p,k in self.rows if (k["group"],k["language"],k["a"],k["b"])==(g,l,a,b))
                        for variant in (d["a"][a],d["b"][b]):
                            self.assertEqual(q.count(variant),1)
    def test_manual_detail_oracle(self):
        # Separately recorded canonical ordinary-reading endpoints (same author).
        expected={"d01":("Майя","Еміль","Maia","Emil"),"d02":("фото","підпис","photograph","caption"),"d03":("2","3","2","3"),"d04":("Роза","Василь","Rosa","Vasyl"),"d05":("біла","жовта","white","yellow"),"d06":("вірш","есе","poem","essay"),"t01":("1","2","1","2"),"t02":("Семену","Риті","Semen","Rita"),"t03":("15:45","16:00","15:45","16:00"),"t04":("1","2","1","2"),"t05":("Соломія","Тарас","Solomiia","Taras"),"t06":("лавка","кошик","bench","basket")}
        for p,k in self.rows:
            self.assertEqual(k["aliases"]["detail"][0],expected[k["group"]][k["b"]+2*(k["language"]=="en")])
    def test_manual_evidence_oracle(self):
        expected={"d01":("2","1","2","1"),"d02":("Таміла","ніхто","Tamila","nobody"),"d03":("у шухляді","на столі","drawer","table"),"d04":("розмарин","м'ята","rosemary","mint"),"d05":("так","невідомо","yes","unknown"),"d06":("так","ні","yes","no"),"t01":("так","ні","yes","no"),"t02":("1","2","1","2"),"t03":("Аліна","Женя","Alina","Zhenia"),"t04":("так","ні","yes","no"),"t05":("ні","невідомо","no","unknown"),"t06":("так","ні","yes","no")}
        for p,k in self.rows:
            self.assertEqual(k["aliases"]["evidence"][0],expected[k["group"]][k["a"]+2*(k["language"]=="en")])
    def test_strict_parse(self):
        for raw in ('{"evidence":"yes","evidence":"no","detail":"x"}','{"evidence":"yes","detail":1}','["yes","x"]','{"evidence":"yes","detail":"x"} extra','{"evidence":"yes","detail":"x","extra":1}'):
            self.assertIsNone(parse(raw))
        self.assertEqual(parse('{"evidence":" ТАК ","detail":"М’ята"}'),{"evidence":"так","detail":"м'ята"})
    def test_missing_duplicate_rejected(self):
        p=predictions(self.keys,"gold")
        for bad in (p[:-1],p+[p[0]],p+[{"id":"alien","raw":"{}"}]):
            with self.assertRaises(ValueError):score(self.keys,bad)
    def test_gold_and_fixed(self):
        k=self.keys;g=score(k,predictions(k,"gold"));self.assertEqual(g["overall"]["joint"],48);self.assertEqual(g["exact_families"],6)
        for axis in ("evidence","detail"):
            x=score(k,predictions(k,"fixed_"+axis))
            self.assertEqual(x["overall"][axis],24);self.assertEqual(x["overall"]["joint"],24);self.assertEqual(x["edges"][axis]["changed_field_correct"],0)
            self.assertEqual(x["edges"][axis]["invariant_field_correct"],24)
    def test_spillover_and_wrong_invariant(self):
        k=self.keys
        for x,y in (("evidence","detail"),("detail","evidence")):
            r=score(k,predictions(k,y+"_spillover"))
            self.assertEqual(r["edges"][x]["recognized_spillover"],24)
            self.assertEqual(r["edges"][x]["joint_endpoints_correct"],0)
        w=score(k,predictions(k,"wrong_both"));self.assertEqual(w["overall"]["joint"],0)
        self.assertEqual(w["bilingual"]["semantic_agreement"],24);self.assertEqual(w["bilingual"]["joint_endpoints_correct"],0)
        self.assertEqual(w["edges"]["evidence"]["wrong_invariant"],24)
    def test_paired_regression(self):
        k=self.keys;r=compare(k,predictions(k,"gold"),predictions(k,"detail_spillover"))
        self.assertEqual(r["transitions"]["detail"]["loss"],24);self.assertEqual(r["transitions"]["evidence"]["loss"],0);self.assertEqual(r["families_with_any_detail_loss"],6)
        self.assertEqual(r["families_with_any_evidence_loss"],0)
if __name__=="__main__":unittest.main()
