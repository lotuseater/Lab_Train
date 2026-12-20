"""Read the public text and sum over A, C, routing and recorder outcomes."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
import re
import unittest

from recording import rows


def enumerate_likelihood(a, c, sign, copy, pos, neg):
    event = joint = plus = 0
    for i, j, route, log in product((0, 1), repeat=4):
        b = i if route else j
        record = pos if b else neg
        count = ((a if i else 10-a) * (c if j else 10-c)
                 * (copy if route else 10-copy) * (record if log else 10-record))
        if i == sign:
            event += count
            plus += count * b
            if not log:
                joint += count
    return F(plus, event), F(joint, event), F(joint, 10000)


class Recording(unittest.TestCase):
    def test_distribution_and_derivation(self):
        groups, controls = defaultdict(dict), Counter()
        splits = defaultdict(set)
        triples = defaultdict(set)
        for r in rows():
            p, sa, fa, sb, fb, copy, pos, neg = map(int, re.findall(r"(\d+)/10", r["problem"]))
            sign = int(re.search(r"A([+−])", r["problem"])[1] == "+")
            self.assertEqual(r["group_id"], f"record-{p}-{sa}-{fa}-{sb}-{fb}")
            splits[sa, fa].add(r["split"])
            d = enumerate_likelihood(sa, sb, sign, copy, pos, neg)
            n = enumerate_likelihood(fa, fb, sign, copy, pos, neg)
            # Common prior denominators cancel. Also check every displayed step result.
            post = p*d[2] / (p*d[2] + (10-p)*n[2])
            self.assertEqual(r["answer_exact"], dict(given_defect=str(d[2]), given_no_defect=str(n[2]), posterior=str(post)))
            self.assertEqual(list(map(F, re.findall(r" = (\d+/\d+)\.", r["answer"]))), [*d, *n, post])
            triples[r["split"]].add((d[2], n[2], post))
            groups[r["group_id"], sign, r["language"]][copy, pos, neg] = post
            controls[r["split"], sa, neg] += 1
        self.assertEqual(len(groups), 288)
        self.assertEqual(len(splits), 6)
        self.assertTrue(all(len(v) == 1 for v in splits.values()))
        self.assertEqual({k for k,v in splits.items() if "public_dev" in v}, {(6,3),(8,1)})
        self.assertFalse(triples["train_candidate"] & triples["public_dev"])
        self.assertFalse({p for _, _, p in triples["train_candidate"]} & {p for _, _, p in triples["public_dev"]})
        for split, sa, _ in list(controls):
            self.assertEqual(controls[split, sa, 2], controls[split, sa, 8])
        for (group, sign, lang), panel in groups.items():
            self.assertEqual(len(panel), 8)
            self.assertEqual(panel, groups[group, sign, "en"])
            for x, y in product((2, 8), repeat=2):
                self.assertEqual(panel[0,x,y] == panel[5,x,y], x == y)
                self.assertEqual(panel[0,x,x], panel[5,y,y])
                for c in (0, 5):
                    self.assertNotEqual(panel[c,x,2], panel[c,x,8])
                    self.assertNotEqual(panel[c,2,x], panel[c,8,x])
