import unittest
from score import load_split
from review_packet import blinded,export,triage,validate
class ReviewPacketTests(unittest.TestCase):
    def setUp(self):
        self.rs=[r for r in load_split("test") if r["language"]=="uk"]
        self.a={k:dict(review_id=k,answer=r["answer"],naturalness="natural",interpretability="unambiguous",note="") for k,r in blinded(self.rs).items()}
    def test_blind_complete_export(self):
        a=export(self.rs);self.assertEqual(len(a),90)
        self.assertTrue(all(set(r)=={"review_id","prompt"} and len(r["review_id"])==24 for r in a))
        self.assertEqual(a,export(list(reversed(self.rs))))
    def test_agreement_gold_control(self):
        d=triage(self.rs,self.a,self.a)
        self.assertEqual(d["overall"]["known_class_agreement"],90)
        self.assertEqual(d["overall"]["flagged"],0)
    def test_unknown_and_issue(self):
        b={k:dict(v) for k,v in self.a.items()};k=next(iter(b))
        b[k].update(answer="невідома нестандартна відповідь",naturalness="minor",note="Штучна перевірка.")
        d=triage(self.rs,b,b)
        self.assertEqual(d["overall"]["text_agreement"],90)
        self.assertEqual(d["overall"]["known_class_agreement"],89)
        self.assertEqual(d["overall"]["flagged"],1)
        self.assertIn("unresolved_semantic_agreement",d["flagged"][0]["flags"])
    def test_incomplete_or_no_reason(self):
        b={k:dict(v) for k,v in self.a.items()};k=next(iter(b));b.pop(k)
        with self.assertRaises(ValueError):validate(self.rs,b)
        b={k:dict(v) for k,v in self.a.items()};b[k]["interpretability"]="ambiguous"
        with self.assertRaises(ValueError):validate(self.rs,b)
if __name__=="__main__":unittest.main()
