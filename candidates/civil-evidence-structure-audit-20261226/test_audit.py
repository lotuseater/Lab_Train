import json,unittest
from audit import features,read,changed_pairs,ROOT
class AuditTests(unittest.TestCase):
    def test_identity_invariance(self):
        # Same word lengths, cases, multiplicities and punctuation; different words.
        a="Red fox. Red sun!";b="Big map. Big pen!"
        self.assertEqual(features(a),features(b))
    def test_position_distinction(self):
        a="Short.\nMuch longer sentence.";b="Much longer sentence.\nShort."
        self.assertEqual(features(a,False),features(b,False))
        self.assertNotEqual(features(a,True),features(b,True))
    def test_data_and_results(self):
        banks=read()
        self.assertEqual({k:len(v) for k,v in banks.items()},{"170-evidence":768,"170-ethics":384,"171":2304,"172":3456})
        report=json.loads((ROOT/"RESULTS.json").read_text())
        for bank,rows in banks.items():
            for lang,models in report["banks"][bank].items():
                for model,metrics in models.items():
                    for split,m in metrics.items():
                        rs=[r for r in rows if r["language"]==lang and r["split"]==split]
                        self.assertEqual(len(rs),m["total"])
                        self.assertEqual(len(changed_pairs(bank,rs)),m["paired_total"])
                        self.assertEqual(sum(v[1] for v in m["groups"].values()),m["total"])
                        self.assertEqual(sum(v[0] for v in m["groups"].values()),m["correct"])
if __name__=="__main__":unittest.main()
