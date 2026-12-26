import unittest,gzip,json
from collections import Counter,defaultdict
from build import build,ROOT,validate
from inverse_check import get_tables,check
from review_v2 import corrected,revised_tables
class ReviewErrata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.original=build();cls.revised=corrected()
    def test_exact_revision_scope(self):
        changed=[r for r in self.revised if "revision_of" in r]
        self.assertEqual(Counter(r["group_id"] for r in changed),{"cefb26-evidence-slides":64,"cefb26-ethics-inventory":32,"cefb26-ethics-lecture":32})
        self.assertTrue(all(r["split"]=="test" for r in changed))
        self.assertEqual(len(self.revised),1152)
    def test_semantic_metadata_preserved(self):
        orig={r["id"]:r for r in self.original}
        for r in self.revised:
            parent=orig[r.get("revision_of",r["id"])]
            self.assertEqual({k:v for k,v in r.items() if k not in ("id","prompt","question","revision_of")},{k:v for k,v in parent.items() if k not in ("id","prompt","question")})
            if "revision_of" not in r:self.assertEqual(r,parent)
            else:self.assertNotEqual(r["prompt"],parent["prompt"])
        validate(self.revised)
    def test_inverse(self):
        for r in self.revised:check(r,revised_tables())
    def test_original_stored_data_not_changed(self):
        by_id={r["id"]:{k:v for k,v in r.items() if k!="question"} for r in self.original}
        for p in ROOT.glob("*.jsonl.gz"):
            with gzip.open(p,"rt") as f:
                for l in f:
                    r=json.loads(l);self.assertEqual(r,by_id[r["id"]])
if __name__=="__main__":unittest.main()
