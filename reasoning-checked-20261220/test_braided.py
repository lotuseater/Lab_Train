"""Check both languages from printed prompts, without the generator's path data."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import re
import unittest

import braided


def parse(row):
    text = row['problem']
    labels = text.split(': ', 1)[1].split('.')[0].split(', ')
    root, start = re.search(r'([A-Z]) = ([01])\.', text).groups()
    target, cut = re.search(r'(?:states of |стани )([A-Z]) [^\d]+ (\d+)\.', text).groups()
    rules = []
    for i, u, v, relation in re.findall(
            r'(\d+)\. ([A-Z]) (?:and|і) ([A-Z]) (?:have|мають) ([^.]+)\.', text):
        if int(i) != len(rules) + 1:
            raise ValueError('missing or misnumbered rule')
        parity = {'the same state': 0, 'opposite states': 1,
                  'однаковий стан': 0, 'протилежні стани': 1}[relation]
        rules.append((u, v, parity))
    return tuple(labels), root, int(start), target, tuple(rules), int(cut)


@lru_cache(None)
def solve(labels, root, start, target, rules, cut):
    # Truth table, including all assignments to switches on redundant branches.
    before, after, witnesses = set(), set(), set()
    for bits in product((0, 1), repeat=len(labels)):
        if bits[labels.index(root)] != start:
            continue
        state = dict(zip(labels, bits))
        original = True
        for k, (u, v, parity) in enumerate(rules, 1):
            if state[u] ^ state[v] != parity:
                if k != cut:
                    break
                original = False
        else:
            if original:
                before.add(state[target])
            after.add(state[target])
            witnesses.add(''.join(map(str, bits)))
    return {'before': sorted(before), 'after': sorted(after)}, witnesses


class TestBraided(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(braided.rows())

    def check_row(self, row):
        labels, root, start, target, rules, cut = spec = parse(row)
        exact, witnesses = solve(*spec)
        self.assertEqual(row['answer_exact'], exact)
        answer = row['answer']
        values = [[int(x) for x in s.split(', ')] for s in re.findall(r'\{([^}]+)\}', answer)]
        self.assertEqual(values, [exact['before'], exact['after']])
        # Replay every rule cited by the worked deduction in order.
        cited = list(map(int, re.match(r'(?:Rules|За правилами) ([\d, ]+)', answer)[1].split(',')))
        path = re.findall(r'([A-Z])=([01])', answer)
        self.assertEqual(path[0], (root, str(start)))
        self.assertEqual(path[-1], (target, str(exact['before'][0])))
        self.assertEqual(len(path), len(cited)+1)
        for k, (u, a), (v, b) in zip(cited, path, path[1:]):
            self.assertEqual((u, v, int(a) ^ int(b)), rules[k-1])
        free = exact['after'] == [0, 1]
        self.assertEqual(cut in cited, free)
        self.assertEqual(int(re.search(r'(?:[Rr]ule|правила|Правило) (\d+)', answer)[1]), cut)
        self.assertEqual(set(re.findall(r'\b[01]{9,}\b', answer)), witnesses if free else set())

    def test_rendered_answers(self):
        for row in self.rows:
            with self.subTest(id=row['id']):
                self.check_row(row)

    def test_corruption(self):
        row = self.rows[0]
        for answer in (re.sub(r'\b[01]{9,}\b', '0'*9, row['answer']),
                       re.sub(r'[A-Z]=[01]', 'X=1', row['answer'], count=1)):
            with self.assertRaises(AssertionError):
                self.check_row(dict(row, answer=answer))

    def test_controls(self):
        groups = defaultdict(dict)
        balance = Counter()
        self.assertEqual(len({r['id'] for r in self.rows}), 1536)
        self.assertEqual(len({r['problem'].casefold() for r in self.rows}), 1536)
        for r in self.rows:
            labels, root, start, target, rules, cut = spec = parse(r)
            self.assertEqual(len(labels), len(set(labels)))
            self.assertEqual(len(rules), len(labels)+(1 if r['split']=='public_dev' else -1))
            self.assertEqual(len({frozenset((u, v)) for u, v, _ in rules}), len(rules))
            self.assertTrue(all({u, v} != {root, target} for u, v, _ in rules))
            self.assertFalse(set(rules[cut-1][:2]) & {root, target})
            balance[r['split'], start, r['answer_exact']['before'][0]] += 1
            groups[r['group_id']][r['variant'], r['language']] = (spec, r['split'], r['answer_exact'])
        self.assertEqual(len(groups), 192)
        for a, b in product((0, 1), repeat=2):
            self.assertEqual(balance['train_candidate', a, b], 288)
            self.assertEqual(balance['public_dev', a, b], 96)
        for quartet in groups.values():
            self.assertEqual(len(quartet), 8)
            self.assertEqual(len({r[1] for r in quartet.values()}), 1)
            for (variant, lang), data in quartet.items():
                self.assertEqual(data, quartet[variant, 'uk'])
            for side in ('left', 'right'):
                a, _, x = quartet['straight-'+side, 'en']
                b, _, y = quartet['crossed-'+side, 'en']
                self.assertEqual(a[:4]+a[5:], b[:4]+b[5:])
                self.assertEqual(sum(i != j for i, j in zip(a[4], b[4])), 2)
                self.assertEqual(a[4][a[5]-1], b[4][b[5]-1])
                self.assertEqual(x['before'], y['before'])
                self.assertNotEqual(x['after'], y['after'])
            for world in ('straight', 'crossed'):
                a, _, x = quartet[world+'-left', 'en']
                b, _, y = quartet[world+'-right', 'en']
                self.assertEqual(a[:-1], b[:-1])
                self.assertNotEqual(a[-1], b[-1])
                self.assertNotEqual(x['after'], y['after'])


if __name__ == '__main__':
    unittest.main()
