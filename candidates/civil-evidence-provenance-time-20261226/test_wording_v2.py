import tempfile,unittest,hashlib,json,gzip
from pathlib import Path
from collections import Counter
from build import ROOT,SPLITS,load
from wording_v2 import *
class WordingRevision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed,cls.report=audit()
        cls.orig=[]
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:cls.orig.extend(json.loads(l) for l in f)
    def test_counts(self):
        self.assertEqual(self.report["rows"],2304)
        self.assertEqual(self.report["template_pairs"],24)
        self.assertEqual(self.report["balanced_bag_strata"],96)
        self.assertEqual(sum(x["all_scope_snapshot_checks"] for x in self.report["counts"].values()),13824)
        self.assertEqual(self.report["counts"]["test"]["A_target_initially_unknown"],208)
    def test_identical_nonprompt(self):
        for a,b in zip(self.orig,self.fixed):
            self.assertEqual({k:v for k,v in a.items() if k!="prompt"},{k:v for k,v in b.items() if k!="prompt"})
            self.assertEqual([i for i,(x,y) in enumerate(zip(a["prompt"].splitlines(),b["prompt"].splitlines())) if x!=y],[6,7])
    def test_mutations(self):
        r=self.orig[0];f=load()[r["group_id"],r["language"]][1]
        v=load_revision()[r["group_id"],r["language"]]
        with self.assertRaises(ValueError):repair(dict(r,prompt=r["prompt"].replace("11:00","10:00")),f,v)
        with self.assertRaises(ValueError):repair(dict(r,support_roots=["E"]),f,v)
        with self.assertRaises((ValueError,KeyError)):repair(r,f,(v[0].replace("{w}","{k1}"),v[1]))
    def test_output_non_destructive(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            emit(self.fixed,a);emit(self.fixed,b)
            for s in SPLITS:
                self.assertEqual((a/f"{s}.jsonl.gz").read_bytes(),(b/f"{s}.jsonl.gz").read_bytes())
            with self.assertRaises(FileExistsError):emit(self.fixed,a)
            with self.assertRaises(ValueError):emit(self.fixed,ROOT)
        verify_sources()
if __name__=="__main__":unittest.main()
