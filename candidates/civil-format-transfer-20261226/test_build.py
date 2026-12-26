import unittest,tempfile
from pathlib import Path
from collections import Counter
from build import ROOT,SPLITS,STORIES,TAIL,build,write,read,dumps
from score import norm,classify,score,compare
from audit import predictions,surface,MODES_CONTROL
class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=list(build());self.keys={s:[k for p,k in self.rows if k["split"]==s] for s in SPLITS}
    def test_counts_split(self):
        self.assertEqual(len(self.rows),96)
        self.assertEqual(Counter(k["split"] for p,k in self.rows),{"dev":48,"test":48})
        self.assertEqual(Counter((k["split"],k["topic"]) for p,k in self.rows),{(s,t):16 for s in SPLITS for t in ("provenance","time","ethics")})
        for x in ("group","genre"):
            self.assertFalse({k[x] for p,k in self.rows if k["split"]=="dev"}&{k[x] for p,k in self.rows if k["split"]=="test"})
    def test_ids_and_prompt_only(self):
        self.assertEqual(len({p["id"] for p,k in self.rows}),96)
        self.assertEqual(len({norm(p["prompt"]) for p,k in self.rows}),96)
        self.assertTrue(all(set(p)=={"id","prompt"} for p,k in self.rows))
    def test_determinism(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d))
            for s in SPLITS:
                for n in (f"{s}.jsonl",f"{s}.key.ndjson"):
                    self.assertEqual((Path(d)/n).read_bytes(),(ROOT/n).read_bytes())
    def test_content_format_orthogonality(self):
        idx={(k["group"],k["language"],k["world"],k["mode"]):(p,k) for p,k in self.rows}
        for g,l,w,m in idx:
            p,k=idx[g,l,w,m];q,j=idx[g,l,w,"object" if m=="plain" else "plain"]
            self.assertEqual(p["prompt"].removesuffix(" "+TAIL[l][m]),q["prompt"].removesuffix(" "+TAIL[l][j["mode"]]))
            self.assertEqual(k["aliases"],j["aliases"])
            self.assertEqual(k["foil"],idx[g,l,1-w,m][1]["aliases"])
            self.assertFalse(set(map(norm,k["aliases"]))&set(map(norm,k["foil"])))
            self.assertFalse(set(map(norm,k["aliases"]+k["foil"]))&set(map(norm,k["other"])))
    def test_manual_answers(self):
        # Separately recorded same-author check, not independent human labels.
        a={"d01":("Стефан","Юліана","Stefan","Juliana"),"d02":("лівому","правому","left","right"),"d03":("у шафі","на полиці","cupboard","shelf"),"d04":("немає","невідомо","absent","unknown"),"d05":("так","невідомо","yes","unknown"),"d06":("так","ні","yes","no"),"t01":("Назар","Олівія","Nazar","Olivia"),"t02":("так","ні","yes","no"),"t03":("Сабіна","Роман","Sabina","Roman"),"t04":("є","немає","present","absent"),"t05":("ні","невідомо","no","unknown"),"t06":("Уляна","Віра","Uliana","Vira")}
        for p,k in self.rows:self.assertEqual(k["aliases"][0],a[k["group"]][k["world"]+2*(k["language"]=="en")])
    def test_raw_whole_only(self):
        k=next(k for p,k in self.rows if k["group"]=="d05" and k["language"]=="uk" and k["world"]==0 and k["mode"]=="plain")
        self.assertTrue(classify(k," ТАК ")["strict"])
        self.assertTrue(classify(k,'{"answer":"так"}')["alternate_correct"])
        self.assertEqual(classify(k,"ні")["content"],"wrong")
        for invalid in ('так.','Відповідь: так','так\nні','{"answer":"так","answer":"ні"}','{"answer":"так","other":1}','{"answer":1}','{"answer":"так"} пояснення','```json\n{"answer":"так"}\n```'):
            self.assertEqual(classify(k,invalid)["content"],"unrecognized")
        self.assertEqual(classify(k,'{"answer":"?"}')["observed"],"object")
        self.assertEqual(classify(k,'{"answer":"?"}')["content"],"unrecognized")
    def test_format_controls(self):
        for k in self.keys.values():
            for m,strict,recognized,alt in (("gold",48,48,0),("always_plain",24,48,24),("always_object",24,48,24),("opposite_format",0,48,48),("wrong_content",0,0,0),("opposite_format_wrong",0,0,0)):
                r=score(k,predictions(k,m));self.assertEqual((r["overall"]["strict"],r["overall"]["recognized_correct"],r["overall"]["alternate_correct"]),(strict,recognized,alt))
    def test_pair_formats(self):
        for k in self.keys.values():
            x=score(k,predictions(k,"always_plain"))["pairs"]["format_plain_vs_object"]
            self.assertEqual(x["strict"]["left_only"],24);self.assertEqual(x["recognized"]["both_correct"],24)
            y=score(k,predictions(k,"always_object"))["pairs"]["format_plain_vs_object"];self.assertEqual(y["strict"]["right_only"],24)
            z=score(k,predictions(k,"object_only_content_wrong"))["pairs"]["format_plain_vs_object"]
            self.assertEqual(z["recognized"]["left_only"],24);self.assertEqual(z["strict"]["left_only"],24)
    def test_counterfactual(self):
        for k in self.keys.values():
            r=score(k,predictions(k,"fixed_world"));self.assertEqual(r["pairs"]["world_0_vs_1"]["recognized"]["left_only"],24);self.assertEqual(r["exact_families"]["recognized"],0)
    def test_unrecognized_is_not_wrong_or_correct(self):
        for k in self.keys.values():
            x=score(k,predictions(k,"ambiguous_extra"))["overall"];self.assertEqual(x["unresolved"],48);self.assertEqual(x["recognized_correct"],0);self.assertEqual(x["recognized_wrong"],0)
            y=score(k,predictions(k,"unrecognized_object"))["overall"];self.assertEqual(y["object_unrecognized"],48);self.assertEqual(y["unresolved"],0)
    def test_paired_regression(self):
        for k in self.keys.values():
            x=compare(k,predictions(k,"gold"),predictions(k,"opposite_format"))
            self.assertEqual(x["transitions"]["strict"]["loss"],48);self.assertEqual(x["transitions"]["recognized"]["loss"],0)
            self.assertEqual(x["families_with_loss"],{"strict":6,"recognized":0})
            y=compare(k,predictions(k,"gold"),predictions(k,"object_only_content_wrong"))
            self.assertEqual(y["transitions"]["recognized"]["loss"],24);self.assertEqual(y["families_with_loss"]["recognized"],6)
    def test_receipt_id_coverage(self):
        k=self.keys["dev"];p=predictions(k,"gold")
        for bad in (p[:-1],p+[p[0]],p+[{"id":"alien","raw":"1"}]):
            with self.assertRaises(ValueError):score(k,bad)
        with self.assertRaises(ValueError):score(self.keys["test"],p)
    def test_accounting(self):
        for k in self.keys.values():
            for m in MODES_CONTROL:
                r=score(k,predictions(k,m));o=r["overall"]
                self.assertEqual(o["n"],o["recognized_correct"]+o["recognized_wrong"]+o["unrecognized"])
                self.assertEqual(o["recognized_correct"],o["strict"]+o["alternate_correct"])
                for a in r["pairs"].values():
                    for cells in a.values():self.assertEqual(sum(cells.values()),24)
    def test_surface(self):
        for s,k in self.keys.items():
            x=surface(k,read(ROOT/f"{s}.jsonl"));self.assertEqual(x["format_pairs"],24);self.assertEqual(x["format_content_identical"],24);self.assertEqual(x["world_pairs"],24)
if __name__=="__main__":unittest.main()
