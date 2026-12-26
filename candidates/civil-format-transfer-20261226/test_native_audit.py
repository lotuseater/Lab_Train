"""Requires compiled pinned native probe; no fabricated model responses."""
import os,json,tempfile,unittest
from pathlib import Path
from native_audit import verify,receipt_raw,run,control,first_line,CASES,FIXTURE
class TestNativeAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab=Path(os.environ["NATIVE_LAB_ROOT"])
        cls.probe=Path(os.environ["NATIVE_PROBE"])
        cls.keys,cls.panel,cls.nk,cls.pins=verify(cls.lab)
        cls.r=run(cls.lab,cls.probe)
    def test_pins_and_coverage(self):
        self.assertEqual(len(self.pins),11);self.assertEqual(len(self.keys),48);self.assertEqual(len(self.panel),48);self.assertEqual(len(self.nk),48)
        self.assertEqual(set(self.r["controls"]),set(CASES))
    def test_shipped_fixture(self):
        a,b=(self.r["receipt"][x] for x in ("original","trained"))
        self.assertEqual((a["native"]["strict"],b["native"]["strict"]),(24,24))
        self.assertEqual((a["native"]["recognized_correct"],b["native"]["recognized_correct"]),(48,24))
        self.assertEqual((a["python_full"]["strict"],b["python_full"]["strict"]),(0,24))
        self.assertEqual((a["python_full"]["recognized_correct"],b["python_full"]["recognized_correct"]),(24,24))
        self.assertEqual(a["differences"]["native_vs_python_first"],0)
        self.assertEqual(b["differences"]["native_vs_python_first"],0)
    def test_gold_opposite_and_wrong(self):
        c=self.r["controls"]
        for case,strict,right in (("gold",48,48),("opposite_form",0,48),("wrong_correct_form",0,0)):
            for f in ("native","python_first","python_full"):
                self.assertEqual((c[case][f]["strict"],c[case][f]["recognized_correct"]),(strict,right))
    def test_prefix_contradiction_and_suffix(self):
        c=self.r["controls"]
        a=c["gold_then_wrong"];self.assertEqual(a["native"]["strict"],48);self.assertEqual(a["python_full"]["strict"],0)
        self.assertEqual(a["differences"]["native_correct_later_wrong"],48)
        b=c["wrong_then_gold"];self.assertEqual(b["native"]["recognized_wrong"],48);self.assertEqual(b["python_full"]["unrecognized"],48);self.assertEqual(b["differences"]["native_wrong_later_correct"],48)
        for case in ("gold_then_neutral","gold_repeated"):
            self.assertEqual(c[case]["differences"]["strict_native_only"],48)
            self.assertEqual(c[case]["differences"]["native_correct_later_wrong"],0)
    def test_pretty_object(self):
        a=self.r["controls"]["pretty_object"]
        self.assertEqual(a["native"]["strict"],24);self.assertEqual(a["python_full"]["strict"],48)
        self.assertEqual(a["differences"]["strict_full_only"],24)
    def test_escaped_key(self):
        a=self.r["controls"]["escaped_key"]
        self.assertEqual(a["native"]["strict"],24);self.assertEqual(a["python_first"]["strict"],48);self.assertEqual(a["differences"]["native_vs_python_first"],24)
        for case in ("duplicate_key","escaped_duplicate_key"):
            x=self.r["controls"][case]
            self.assertEqual(x["native"]["strict"],24);self.assertEqual(x["python_full"]["strict"],24)
            self.assertEqual(x["native"]["unresolved"],24)
    def test_nfc(self):
        a=self.r["controls"]["nfd_alias"]
        self.assertEqual(a["native"]["strict"],44);self.assertEqual(a["python_full"]["strict"],48)
        self.assertEqual(a["differences"]["native_vs_python_first"],4)
        self.assertTrue(all(e["lang"]=="uk" for e in a["rows"] if e["native"]!=e["python_full"]))
    def test_leading_blank(self):
        a=self.r["controls"]["leading_blank"];self.assertEqual(a["native"]["strict"],48);self.assertEqual(a["python_full"]["strict"],48)
        self.assertEqual(first_line("\t \n\r\n  yes \nno"),"yes")
    def test_partition(self):
        for a in (*self.r["controls"].values(),*self.r["receipt"].values()):
            for f in ("native","python_first","python_full"):
                c=a[f];self.assertEqual(c["n"],48)
                self.assertEqual(c["recognized_correct"],c["strict"]+c["alternate_correct"])
                self.assertEqual(c["recognized_correct"]+c["recognized_wrong"]+c["unrecognized"],48)
    def test_receipt_fail_closed(self):
        o=json.loads((self.lab/FIXTURE).read_text())
        samples=o["compare"]["text"]["samples"]
        variants=[samples[:-1],samples+[samples[0]], [{**samples[0],"prompt":samples[0]["prompt"][-30:]}]+samples[1:],
                  [{**samples[0],"original":1}]+samples[1:], [{**samples[0],"reference_answer":"?"}]+samples[1:]]
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"receipt.json"
            for bad in variants:
                p.write_text(json.dumps({"compare":{"text":{"samples":bad}}},ensure_ascii=False))
                with self.assertRaises(ValueError):receipt_raw(p,self.panel,self.nk)
if __name__=="__main__":unittest.main()
