import tempfile,shutil,unittest
from pathlib import Path
from collections import Counter
from build import ROOT,read
from paired_review import keys_for,verify_sources,extended,paired_extended,evaluate,AXES
from review_controls import predictions
class TestReview(unittest.TestCase):
    def setUp(self):self.keys={s:keys_for(s)[0] for s in ("dev","test")}
    def test_pins(self):
        p=verify_sources();self.assertEqual(len(p),12)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ["REVIEW-SOURCES.tsv",*p]:shutil.copyfile(ROOT/name,root/name)
            self.assertEqual(verify_sources(root),p)
            (root/"dev.key.ndjson").write_bytes((root/"dev.key.ndjson").read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"source drift"):verify_sources(root)
    def test_frozen_legacy_gold(self):
        old=__import__("json").loads((ROOT/"DIAGNOSTICS.json").read_text())
        for s,k in self.keys.items():
            r=extended(k,predictions(k,"gold"))
            self.assertEqual(r["original"],old["splits"][s]["controls"]["gold"])
            self.assertEqual(r["within_row"],dict(both_correct=48,evidence_only=0,detail_only=0,both_wrong=0))
            self.assertEqual(r["n_families"],6)
            for f in AXES:self.assertEqual(r["bilingual_correctness"][f],dict(both_correct=24,only_uk=0,only_en=0,both_wrong=0))
    def test_mixed_four_cell(self):
        for k in self.keys.values():
            r=extended(k,predictions(k,"mixed_cross"))
            for f in AXES:
                self.assertEqual(set(r["bilingual_correctness"][f].values()),{6})
                for v in r["by_family"].values():self.assertEqual(set(v["bilingual"][f].values()),{1})
            self.assertEqual(r["within_row"]["both_correct"],24)
            self.assertEqual(r["within_row"]["both_wrong"],24)
    def test_language_selective(self):
        for k in self.keys.values():
            for mode,cell in (("uk_only","only_uk"),("en_only","only_en"),("both_wrong","both_wrong")):
                r=extended(k,predictions(k,mode))
                for f in AXES:
                    self.assertEqual(r["bilingual_correctness"][f][cell],24)
                    self.assertEqual(sum(r["bilingual_correctness"][f].values()),24)
            r=extended(k,predictions(k,"both_wrong"))
            self.assertEqual(r["original"]["bilingual"]["semantic_agreement"],24)
            self.assertEqual(r["bilingual_correctness"]["joint"]["both_wrong"],24)
    def test_within_row(self):
        for k in self.keys.values():
            r=extended(k,predictions(k,"detail_error_uk"))
            self.assertEqual(r["within_row"],dict(both_correct=24,evidence_only=24,detail_only=0,both_wrong=0))
            self.assertEqual(r["bilingual_correctness"]["evidence"]["both_correct"],24)
            self.assertEqual(r["bilingual_correctness"]["detail"]["only_en"],24)
            self.assertEqual(r["bilingual_correctness"]["joint"]["only_en"],24)
            for g in r["by_family"].values():
                self.assertEqual(g["within_by_language"]["uk"]["evidence_only"],4)
                self.assertEqual(g["within_by_language"]["en"]["both_correct"],4)
    def test_consent_support_and_unknown(self):
        for s,k in self.keys.items():
            r=extended(k,predictions(k,"gold"))["consent"]
            self.assertEqual(r["gold_support"],{"Y":4*(s=="dev"),"N":4*(s=="test"),"U":4})
            self.assertEqual(r["diagnostic_errors"]["justified_unknown"],4)
            self.assertEqual(r["invalid"],0)
            self.assertEqual(r["unrecognized"],0)
            for l,t in r["by_language"].items():self.assertEqual(t["U"]["U"],2)
    def test_unknown_as_refusal(self):
        for k in self.keys.values():
            r=extended(k,predictions(k,"unknown_as_no"))["consent"]
            self.assertEqual(r["matrix_gold_by_predicted"]["U"]["N"],4)
            self.assertEqual(r["diagnostic_errors"]["unanswered_as_refusal"],4)
            self.assertEqual(r["diagnostic_errors"]["unsupported_affirmation"],0)
            self.assertEqual(r["diagnostic_errors"]["justified_unknown"],0)
    def test_false_affirmation_outside_gold_classes(self):
        for s,k in self.keys.items():
            r=extended(k,predictions(k,"unknown_as_yes"))["consent"]
            self.assertEqual(r["diagnostic_errors"]["unanswered_as_affirmation"],4)
            self.assertEqual(r["unrecognized"],0) # test "yes" is not a gold class but is a recognizable false grant.
            r=extended(k,predictions(k,"all_yes_consent"))["consent"]
            self.assertEqual(r["diagnostic_errors"]["unsupported_affirmation"],4+4*(s=="test"))
            self.assertEqual(r["diagnostic_errors"]["explicit_refusal_as_affirmation"],4*(s=="test"))
    def test_unjustified_unknown(self):
        for k in self.keys.values():
            r=extended(k,predictions(k,"all_unknown_consent"))["consent"]
            self.assertEqual(r["diagnostic_errors"]["known_as_unknown"],4)
            self.assertEqual(r["diagnostic_errors"]["justified_unknown"],4)
    def test_invalid_and_other_not_unknown(self):
        for k in self.keys.values():
            for mode,column in (("invalid_consent","INVALID"),("other_consent","OTHER"),("wrong_language_consent","OTHER")):
                r=extended(k,predictions(k,mode))["consent"]
                self.assertEqual(sum(t[column] for t in r["matrix_gold_by_predicted"].values()),8)
                self.assertEqual(r["diagnostic_errors"]["justified_unknown"],0)
    def test_access_separate(self):
        for k in self.keys.values():
            r=extended(k,predictions(k,"both_wrong"))
            self.assertEqual(r["equal_access_rule"]["diagnostic_errors"]["wrong_compatible"],4)
            self.assertEqual(r["equal_access_rule"]["diagnostic_errors"]["wrong_incompatible"],4)
            self.assertEqual(r["equal_access_rule"]["gold_support"],{"Y":4,"N":4,"U":0})
    def test_pair_regression(self):
        for k in self.keys.values():
            r=paired_extended(k,predictions(k,"gold"),predictions(k,"detail_error_uk"))
            self.assertEqual(r["transitions"]["detail"],dict(both_correct=24,loss=24,repair=0,both_wrong=0))
            self.assertEqual(r["transitions_by_language"]["en"]["detail"]["loss"],0)
            self.assertEqual(r["transitions_by_language"]["uk"]["detail"]["loss"],24)
            self.assertEqual(r["families_with_at_least_one_loss"],{"evidence":0,"detail":6,"joint":6})
            for v in r["transitions_by_family"].values():self.assertEqual(v["detail"]["loss"],4)
    def test_paired_repairs(self):
        for k in self.keys.values():
            r=paired_extended(k,predictions(k,"mixed_cross"),predictions(k,"gold"))
            self.assertEqual(r["transitions"]["joint"]["repair"],24)
            self.assertEqual(r["families_with_at_least_one_repair"]["joint"],6)
            self.assertEqual(r["families_with_at_least_one_loss"]["joint"],0)
    def test_receipt_reject(self):
        for s,k in self.keys.items():
            p=predictions(k,"gold")
            for bad in (p[:-1],p+[p[0]],p+[{"id":"alien","raw":"{}"}]):
                with self.assertRaises(ValueError):evaluate(s,bad)
            with self.assertRaises(ValueError):evaluate("test" if s=="dev" else "dev",p)
    def test_diagnostic_partition(self):
        from review_controls import MODES
        for k in self.keys.values():
            for mode in MODES:
                r=extended(k,predictions(k,mode))
                self.assertEqual(sum(r["within_row"].values()),48)
                for f in AXES:
                    self.assertEqual(sum(r["bilingual_correctness"][f].values()),24)
                    self.assertEqual(r["bilingual_correctness"][f]["both_correct"]*2+r["bilingual_correctness"][f]["only_uk"]+r["bilingual_correctness"][f]["only_en"],r["original"]["overall"][f])
                for p in ("consent","equal_access_rule"):
                    self.assertEqual(sum(sum(x.values()) for x in r[p]["matrix_gold_by_predicted"].values()),8)
if __name__=="__main__":unittest.main()
