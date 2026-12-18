import unittest
from blind_temporal import evaluate, perturb, select
from temporal_diagnostic import build
from generator import FRAMES

class BlindTemporalTest(unittest.TestCase):
    def test_pairs(self):
        for group, frames, _ in build():
            start = (FRAMES-group[0])//2
            oracle = (start-1, start+group[0])
            stress = perturb(frames, oracle)
            self.assertEqual(select(frames), oracle)
            self.assertIsNone(select(stress))
            for i in range(FRAMES):
                self.assertEqual(stress[i] == frames[i], not (oracle[0]<i<oracle[1]))
    def test_counts(self):
        c = evaluate()
        for arm in ('clean','stress'):
            self.assertEqual(c[arm,'total'],800)
            self.assertEqual(c[arm,'oracle_correct'],800)
            self.assertEqual(c[arm,'oracle_refusal'],0)
        self.assertEqual(c['clean','blind_correct'],800)
        self.assertEqual(c['stress','blind_correct'],0)
        self.assertEqual(c['stress','blind_refusal'],800)
