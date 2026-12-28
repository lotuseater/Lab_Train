from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, direct, worlds_oracle
from score import read, score

DATA = Path(__file__).parent/"data"


class PolarityTests(unittest.TestCase):
    def test_oracles_exhaustive(self):
        for v in product((-1,0,1),repeat=3):
            for mode in ("all","none"):
                self.assertEqual(direct(v,mode),worlds_oracle(v,mode))

    def test_rebuild(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            build(p)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(),(p/path.name).read_bytes())

    def test_perfect_and_polarity_shortcut(self):
        keys = read(DATA/"dev-key.jsonl.gz")
        oracle = [{"id":k["id"],"answer":k["label"]} for k in keys]
        self.assertEqual(score(keys,oracle)["complete_worlds"],72)
        self.assertEqual(score(keys,oracle[1:])["complete_worlds"],71)
        labels={"en":("unknown","false"),"uk":("невідомо","хиба")}
        heuristic=[{"id":k["id"],"answer":labels[k["language"]][k["mode"]=="none"]} for k in keys]
        result=score(keys,heuristic)
        self.assertEqual(result["rows"]["all"]["class_correct"],1440)
        self.assertEqual(result["rows"]["all"]["rows"],3456)
        self.assertEqual(result["pairs"]["both_correct"],0)


if __name__=="__main__":
    unittest.main()
