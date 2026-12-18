import unittest
from collections import defaultdict, Counter
from temporal_diagnostic import build, ceiling, BOTH
from generator import FRAMES, render


class TemporalDiagnosticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(build())

    def test_groups_and_unique_pixels(self):
        groups = defaultdict(list)
        for group, frames, target in self.rows:
            groups[group].append((frames, target))
        self.assertEqual(len(groups), 160)
        self.assertEqual(len(self.rows), 800)
        self.assertEqual(len({frames for _, frames, _ in self.rows}), 800)
        for rows in groups.values():
            self.assertEqual(Counter(t for _, t in rows), {BOTH: 1, ('bounce',): 2, ('pass',): 2})
            self.assertEqual(len({(f[0], f[-1]) for f, _ in rows}), 1)

    def test_only_marker_pixels_change(self):
        for group, frames, target in self.rows:
            contact, phase, placement = group
            before = (FRAMES-contact)//2
            base = render(*group, 'bounce', 'symmetric')
            sides = []
            for tick, (original, observed) in enumerate(zip(base, frames)):
                self.assertFalse(original-observed)
                extra = observed-original
                if tick in (before-1, before+contact) and target != BOTH:
                    self.assertEqual(len(extra), 1)
                    x, y = next(iter(extra))
                    self.assertEqual(y, 5+2*placement)
                    self.assertIn(x-16-phase, (-6, 6))
                    sides.append(x-16-phase)
                else:
                    self.assertFalse(extra)
            if target != BOTH:
                self.assertEqual(target, ('bounce' if sides[0] == sides[1] else 'pass',))

    def test_pixel_equivalence_ceilings(self):
        for view, total, singleton in [('endpoints',320,320), ('before',480,320),
                ('after',480,320), ('both',800,640), ('full',800,640)]:
            with self.subTest(view=view):
                self.assertEqual(ceiling(self.rows, view), total)
                self.assertEqual(ceiling(self.rows, view, True), singleton)


if __name__ == '__main__':
    unittest.main()
