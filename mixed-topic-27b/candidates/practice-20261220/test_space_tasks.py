"""Check rendered grids with inverse mapping and pairwise set union."""
from collections import defaultdict
from itertools import combinations
import json
import re
import unittest

import space_tasks


def parse(q):
    board = q.split()[1].split("/")
    dx, dy = map(int, re.search(r"= \((-?\d+), (-?\d+)\)", q).groups())
    diagonal = "or a corner" in q or "або вершину" in q
    src = {(x,y) for y,row in enumerate(board) for x,c in enumerate(row) if c == "#"}
    marks = {(x,y) for x in range(len(board[0])) for y in range(len(board)) if (x-dx, y-dy) in src}
    return src, marks, dx, dy, diagonal


def shape(points):
    # D4 and translation invariant, for both original and clipped masks.
    forms = []
    for a in (1, -1):
        for b in (1, -1):
            for swap in (True, False):
                pts = [(a*y,b*x) if swap else (a*x,b*y) for x,y in points]
                x0, y0 = map(min, zip(*pts))
                forms.append(tuple(sorted((x-x0,y-y0) for x,y in pts)))
    return min(forms)


class TestClipping(unittest.TestCase):
    def test_rendered(self):
        rows = list(space_tasks.rows())
        self.assertEqual(len(rows), 240)
        self.assertEqual(len({r["prompt"] for r in rows}), 240)
        for row in rows:
            src, marks, _, _, diagonal = parse(row["prompt"])
            self.assertLess(len(marks), len(src))
            parts = [{p} for p in marks]
            for p, q in combinations(marks, 2):
                squared = sum((a-b)**2 for a,b in zip(p,q))
                if squared <= 1 + int(diagonal):
                    merged = [s for s in parts if p in s or q in s]
                    parts = [s for s in parts if s not in merged] + [set.union(*merged)]
            answer, why = row["response"].split("]", 1)
            self.assertEqual(json.loads(answer+"]"), sorted(map(len,parts), reverse=True))
            self.assertEqual(re.findall(r"\d+", why), [str(len(marks))])

    def test_contrasts(self):
        groups, owners = defaultdict(dict), {}
        for r in space_tasks.rows():
            group = r["group"]
            src, marks, x, y, diag = parse(r["prompt"])
            for points in (src, marks):
                self.assertEqual(owners.setdefault(shape(points), group), group)
            groups[group][x,y,diag,r["lang"]] = (r["response"].split("]")[0], len(marks))
        self.assertEqual(len(groups), 30)
        for variants in groups.values():
            self.assertEqual(len(variants), 8)
            self.assertEqual(len({n for _,n in variants.values()}), 1)
            for (x,y,d,_), result in variants.items():
                self.assertEqual(result, variants[x,y,d,"uk"])
                self.assertNotEqual(result, variants[-x,-y,d,"en"])
                self.assertNotEqual(result, variants[x,y,not d,"uk"])


if __name__ == "__main__":
    unittest.main()
