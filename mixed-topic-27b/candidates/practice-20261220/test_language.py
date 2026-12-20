"""Check the requested edits, switched roles, boundary cases and legacy patch."""
from collections import Counter, defaultdict
import hashlib
import operator
from pathlib import Path
import re
import runpy
import unittest

import language


class LanguageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.by_family = defaultdict(list)
        for r in language.rows():
            cls.by_family[r['family']].append(r)

    def test_legacy_patch_scope(self):
        path = Path(language.__file__).resolve().parent.parent / 'all-topics-20261215' / 'concise.py'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         '208abc4b608fc0d4c4ecf27599ed6d61ab044e886da650a555fc8bb17be0e6f0')
        fixed = {}
        for topic, lang, prompt, response, group in runpy.run_path(str(path))['examples']():
            r = dict(topic=topic, language=lang, group_id='concise.py:' + group, split='train',
                     prompt=prompt, response=response)
            self.assertIsNone(language.repair(dict(r, split='check')))
            patched = language.repair(r)
            if not patched:
                continue
            new_p, new_a = patched
            self.assertEqual((lang, group), ('uk', 'compact-capacity'))
            self.assertEqual(re.findall(r'\d+', prompt), re.findall(r'\d+', new_p))
            self.assertEqual(re.findall(r'\d+', response), re.findall(r'\d+', new_a))
            self.assertLessEqual(len(new_a.split()), 7)
            self.assertIn('щонайбільше', new_a)
            self.assertIsNone(language.repair(dict(r, prompt=new_p, response=new_a)))
            with self.assertRaises(ValueError):
                language.repair(dict(r, prompt='інший текст'))
            fixed[int(new_a.split()[-2])] = new_a.split()[-1]
        self.assertEqual(fixed, {21: 'особа.', 22: 'особи.', 23: 'особи.', 24: 'особи.',
                                 31: 'особа.', 32: 'особи.', 33: 'особи.', 34: 'особи.'})

    def test_agreement(self):
        # Check against a finite table of endings instead of calling a form selector.
        seen = defaultdict(set)
        for r in self.by_family['number-agreement']:
            source = r['prompt'].splitlines()[-1]
            head, num, word = r['response'][:-1].rsplit(' ', 2)
            self.assertEqual(source.rsplit(' ', 1)[0], head + ' ' + num)
            one, few, many = next(obj[1:] for obj in language._OBJECTS if obj[0] == head)
            n = int(num) % 100
            if n in {21, 31}:
                self.assertEqual(word, one)
            elif n in {22, 23, 24}:
                self.assertEqual(word, few)
            else:
                self.assertIn(n, {11, 12, 13, 14, 25, 26, 27, 28, 29})
                self.assertEqual(word, many)
            seen[r['group'], num].add(source == r['response'])
        self.assertEqual(len(seen), 108)
        self.assertTrue(all(states == {False, True} for states in seen.values()))

    def test_cases(self):
        # Nominative, vocative, dative. Include consonant changes and soft endings.
        table = """
Марія Маріє Марії
Олена Олено Олені
Ірина Ірино Ірині
Надія Надіє Надії
Леся Лесю Лесі
Софія Софіє Софії
Ольга Ольго Ользі
Віра Віро Вірі
Катерина Катерино Катерині
Юлія Юліє Юлії
Марта Марто Марті
Дарина Дарино Дарині
Христина Христино Христині
Тетяна Тетяно Тетяні
Ганна Ганно Ганні
Наталя Наталю Наталі
Поліна Поліно Поліні
Лідія Лідіє Лідії
Світлана Світлано Світлані
Оксана Оксано Оксані
Валерія Валеріє Валерії
Галина Галино Галині
Олеся Олесю Олесі
Лариса Ларисо Ларисі
"""
        names = {a: (b, c) for a, b, c in map(str.split, table.strip().splitlines())}
        orders = set()
        for r in self.by_family['name-roles']:
            start, pair = r['prompt'].splitlines()
            first, last = pair.split(', ')
            orders.add((first, last))
            item = start.split('.')[0].removeprefix('Попроси передати ')
            self.assertEqual(r['response'],
                             f'{names[first][0]}, передай, будь ласка, {item} {names[last][1]}.')
        self.assertEqual(set(names), {a for a, _ in orders})
        self.assertEqual(orders, {(b, a) for a, b in orders})

    def test_reading_pairs(self):
        # A structural check only. The natural-language readings require human review.
        groups = defaultdict(set)
        for r in self.by_family['resolve-reference']:
            self.assertEqual(r['response'].count('.'), 1)
            groups[r['group'], r['prompt'].splitlines()[1]].add(r['response'])
        self.assertEqual(len(groups), 8)
        self.assertTrue(all(len(options) == 2 for options in groups.values()))

    def test_bounds(self):
        comparators = {'<': operator.lt, '>': operator.gt, '<=': operator.le, '>=': operator.ge}
        signs = Counter()
        for r in self.by_family['compact-bounds']:
            prompt = r['prompt']
            x, op, n = r['response'].split()
            self.assertEqual(x, 'x')
            self.assertEqual(re.findall(r'\d+', prompt), [n])
            signs[r['lang'], op] += 1
            rejected = 'Роботу відхиляють' in prompt or 'is rejected' in prompt
            condition = re.search(r'(?:коли x |if x is )(.+?) \d+', prompt)[1]
            # Below, at, above. Test denotations, including the exact cutoff.
            patterns = {
                'не менше ніж': '011', 'at least': '011',
                'не більше ніж': '110', 'at most': '110',
                'більше ніж': '001', 'greater than': '001',
                'менше ніж': '100', 'less than': '100',
            }
            for offset, bit in zip((-1, 0, 1), patterns[condition]):
                self.assertEqual(comparators[op](int(n) + offset, int(n)), (bit == '1') != rejected)
        self.assertEqual(signs, {(lang, op): 24 for lang in ('uk', 'en') for op in comparators})

    def test_confirmation(self):
        counts = Counter()
        for r in self.by_family['compact-status']:
            _, *lines = r['prompt'].splitlines()
            rooms = [line.split()[0] for line in lines]
            self.assertEqual(len(set(rooms)), 2)
            choices = [k for k, line in enumerate(lines)
                       if line.endswith(('— підтверджено', '— confirmed'))]
            self.assertLessEqual(len(choices), 1)
            index = choices[0] if choices else None
            counts[r['lang'], index] += 1
            missing = {'uk': 'невідомо', 'en': 'unknown'}[r['lang']]
            self.assertEqual(r['response'], rooms[index] if choices else missing)
        self.assertEqual(counts, {(lang, k): 24 for lang in ('uk', 'en') for k in (0, 1, None)})


if __name__ == '__main__':
    unittest.main()
