"""Validate short evidence controls and the archived Ukrainian prompt layouts."""
from collections import Counter, defaultdict
import gzip
import importlib.util
import io
import json
from pathlib import Path
import re
import unicodedata
import unittest

import read_uk as u

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT/'all-topics-20261215'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


legacy = load('old_uk_screen', ARCHIVE/'filter_uk.py')
previous = load('previous_uk_edits', ROOT/'refined-20261220/ukrainian.py')


def archived():
    parts = sorted((ARCHIVE/'release').glob('train.jsonl.gz.part*'))
    with gzip.open(io.BytesIO(b''.join(p.read_bytes() for p in parts))) as stream:
        for line in stream:
            if b'"topic":"ukrainian"' not in line:
                continue
            r = json.loads(line)
            change = previous.repair(r)
            if change:
                r['prompt'], r['response'], _ = change
            yield r


def norm(prompt):
    return ' '.join(unicodedata.normalize('NFKC', prompt).casefold().split())


class Ukrainian(unittest.TestCase):
    def test_archive(self):
        reasons, short, seen = Counter(), Counter(), set()
        for row in archived():
            p, a = row['prompt'], row['response']
            result = u.repair(row)
            if result:
                p, a, reason = result
                reasons[reason] += 1
                self.assertIsNone(u.repair(dict(row, prompt=p, response=a)))
                if reason == 'uk-edit-punctuation':
                    self.assertEqual(p, row['prompt'])
                    self.assertEqual(re.findall(r'\w+', a), re.findall(r'\w+', row['response']))
                else:
                    source = legacy.passage(row['prompt'])
                    self.assertTrue(source)
                    self.assertEqual(legacy.passage(p), source)
                    if a != row['response']:
                        if reason == 'uk-season-span':
                            self.assertEqual(a, 'Тринадцятий сезон')
                            self.assertTrue('13,3 мільйона' in source and a in source)
                        else:
                            self.assertIn(row['response'], legacy.NO_ANSWER)
                            self.assertEqual(a, 'Не зазначено.')
                    if a not in legacy.NO_ANSWER | {'Не зазначено.'}:
                        self.assertIn(a, source)
            if p.startswith(u._SHORT):
                self.assertLessEqual(len(a.split()), 2)
                short[a == 'Не зазначено.'] += 1
            key = norm(p)
            self.assertNotIn(key, seen)
            seen.add(key)
        self.assertEqual(short, {False:707, True:186})
        self.assertEqual(reasons, {'uk-edit-punctuation':215, 'uk-question':108,
                                  'uk-season-span':1, 'uk-short-abstention':186,
                                  'uk-reading-instruction':1380})
        self.assertFalse(seen & {norm(r['prompt']) for r in u.rows()})

    def test_controls(self):
        groups, seen = defaultdict(dict), set()
        for r in u.rows():
            p, a = r['prompt'], r['response']
            self.assertNotIn(norm(p), seen)
            seen.add(norm(p))
            passage = legacy.passage(p)
            facts = re.findall(r'«(\w+)» завдовжки (\d+,\d км) (відкрили|планують відкрити) (\d+ \w+)\.', passage)
            self.assertEqual(len(facts), 2)
            self.assertCountEqual([f[2] for f in facts], ['відкрили', 'планують відкрити'])
            question = p.split('\n\n')[-1]
            name, = re.findall(r'«(\w+)»', question)
            (_, length, status, date), = [f for f in facts if f[0] == name]
            self.assertEqual(length.split(',')[0], date.split()[0])
            when = 'Коли фактично' in question
            answer = date if status == 'відкрили' else 'Не зазначено.'
            self.assertEqual(a, answer if when else length)
            self.assertEqual(len(a.split()), 2)
            groups[r['group']].setdefault((name, when), []).append(a)
        self.assertEqual((len(groups), len(seen)), (24, 192))
        for pairs in groups.values():
            self.assertEqual(len(pairs), 4)
            for (_, when), answers in pairs.items():
                self.assertEqual(len(answers), 2)
                self.assertEqual(len(set(answers)), 2 if when else 1)
                self.assertEqual(answers.count('Не зазначено.'), int(when))

    def test_guards(self):
        row = dict(topic='ukrainian', language='uk', split='train', author='ua-gec',
                   source='data/ft/uk/packed-gec-L2048-v2', prompt='Виправ текст.', response='- Вже не впізнає!')
        self.assertEqual(u.repair(row)[1], '— Вже не впізнає!')
        for change in (dict(topic='values'), dict(topic='politics'), dict(author='qwen'),
                       dict(source='unknown'), dict(language='en'), dict(split='check')):
            self.assertIsNone(u.repair(dict(row, **change)))
        for a in ('Відстань — 2,3 км.', 'Від 0 до 2... далі.', 'Прочитай «... і так далі».', 'Або і т. д.'):
            self.assertIsNone(u.repair(dict(row, response=a)))
        self.assertEqual(u._fix('iPod якого покоління?'), 'iPod якого покоління?')


if __name__ == '__main__':
    unittest.main()
