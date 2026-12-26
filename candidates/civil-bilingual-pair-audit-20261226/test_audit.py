import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from pair_audit import Panel,ROOT,CELLS,NEITHER,predictions,verify_sources

class PairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel=Panel("rule");cls.gold={r["id"]:r["answer"] for r in cls.panel.rows}
    def test_exact_complete(self):
        p=self.panel;g=self.gold
        self.assertEqual(p.report(g)["overall"]["correctness"]["both_correct"],112)
        for bad in ({k:v for k,v in list(g.items())[1:]},{**g,"foreign":"yes"}):
            with self.assertRaises(ValueError):p.report(bad)
    def test_unmapped_never_agreement(self):
        p=self.panel;allbad={i:"wrong prose" for i in self.gold}
        s=p.report(allbad)["overall"]
        self.assertEqual(s["correctness"]["neither"],112)
        self.assertEqual(s["neither"]["both_unmapped"],112)
        self.assertEqual(s["same_raw_both_unmapped"],112)
        self.assertEqual(s["known_agreement"],0)
    def test_paired_transition_and_transliteration(self):
        p=self.panel
        wrong={r["id"]:("nevidomo" if r["language"]=="uk" and r["answer"]=="невідомо" else r["answer"]) for r in p.rows}
        s=p.compare(self.gold,wrong)
        n=sum(r["language"]=="uk" and r["answer"]=="невідомо" for r in p.rows)
        self.assertGreater(n,0)
        self.assertEqual(s["after"]["overall"]["correctness"]["en_only"],n)
        self.assertEqual(s["correctness_transitions"]["both_correct"]["en_only"],n)
        self.assertEqual(sum(sum(v.values()) for v in s["correctness_transitions"].values()),112)
    def test_known_wrong_vs_unmapped(self):
        p=self.panel;pred={}
        for pair in p.pairs.values():
            u,e=pair["uk"],pair["en"]
            w=("no","ні") if e["answer"]!="no" else ("yes","так")
            pred[u["id"]]=w[1];pred[e["id"]]=w[0]
        s=p.report(pred)["overall"]
        self.assertEqual(s["neither"]["same_known_wrong"],112)
        self.assertEqual(s["known_agreement"],112)
        self.assertEqual(s["correctness"]["both_correct"],0)
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"p.jsonl"
            for x in ['{"id":"a","id":"b","answer":"yes"}','{"id":"a","answer":"yes"}\n{"id":"a","answer":"no"}']:
                f.write_text(x)
                with self.assertRaises(ValueError):predictions(f)
    def test_all_controls(self):
        # Persisted controls read only after actual execution, check all partitions.
        d=json.loads((ROOT/"DIAGNOSTICS.json").read_text())
        for panel,v in d["panels"].items():
            for k,r in v["cases"].items():
                self.assertEqual(sum(r["correctness"].values()),r["pairs"],(panel,k))
                self.assertEqual(sum(r["neither"].values()),r["correctness"]["neither"],(panel,k))
                self.assertLessEqual(r["known_agreement"],r["both_known"])
        q=d["panels"]["order"]["cases"]["last_A_in_presentation"]
        self.assertEqual(q["known_agreement"],2304)
        self.assertEqual(q["correctness"]["both_correct"],1632)
        self.assertEqual(q["neither"]["same_known_wrong"],672)
    def test_pinned_sources(self):verify_sources()

if __name__=="__main__":unittest.main()
