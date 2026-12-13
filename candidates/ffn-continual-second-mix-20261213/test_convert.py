"""Run against three independently generated, pinned public seed directories."""
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from convert import convert

ROOT = Path(os.environ.get('FFN_CANDIDATE_ROOT', '.'))
REF = Path(__file__).with_name('REFERENCE.json')


def read(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


class Conversion(unittest.TestCase):
    def test_three_seed_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seed in range(3):
                src = ROOT / f's{seed}'
                dst = Path(tmp) / f's{seed}'
                result = convert(src, dst, REF)
                self.assertEqual((result['seed'], result['rows'], result['selection']), (seed, [28800, 10800], 3600))
                manifest = json.loads((dst / 'manifest.json').read_text())
                people = {r['person']: r['name'] for r in read(dst / 'people.tsv')}
                self.assertEqual(len(people), 600)
                gold = {(r['person'], r['attr']): r['value'] for r in read(dst / 'facts.tsv')}
                self.assertEqual(len(gold), 3600)
                for n, srcname, field in [('train.tsv', 'train.jsonl', 'full_text'), ('questions.tsv', 'template-heldout.jsonl', 'prompt')]:
                    source = [json.loads(x) for x in (src / srcname).read_text().splitlines()]
                    actual = read(dst / n)
                    self.assertEqual(len(actual), len(source))
                    for x, y in zip(actual, source):
                        self.assertEqual((people[x['person']], x['attr'], int(x['batch']), int(x['template'])),
                                         (y['entity'], y['attribute'], y['batch'], y['template_id'] + 1))
                        self.assertEqual(x['text' if n == 'train.tsv' else 'prompt'], y[field])
                        if n == 'questions.tsv':
                            vals = [x[f'c{i}'] for i in range(10)]
                            self.assertEqual(set(vals), set(y['candidate_values']))
                            self.assertEqual(vals[int(x['correct'])], y['target'].strip())
                            self.assertEqual(vals[int(x['correct'])], gold[x['person'], x['attr']])
                for line in (dst / 'SHA256SUMS').read_text().splitlines():
                    h, n = line.split('  ')
                    self.assertEqual(hashlib.sha256((dst / n).read_bytes()).hexdigest(), h)
                self.assertEqual(manifest['status'], 'public_candidate_not_admitted')
                dst2 = Path(tmp) / f'repeat{seed}'
                self.assertEqual(convert(src, dst2, REF), result)
                self.assertEqual({p.name:p.read_bytes() for p in dst.iterdir()}, {p.name:p.read_bytes() for p in dst2.iterdir()})

    def test_refuse_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'destination exists'):
                convert(ROOT / 's0', Path(tmp), REF)

    def test_refuse_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'src'
            shutil.copytree(ROOT / 's0', src)
            with (src / 'train.jsonl').open('ab') as f:
                f.write(b'\n')
            dst = Path(tmp) / 'dst'
            with self.assertRaisesRegex(ValueError, 'pinned seed'):
                convert(src, dst, REF)
            self.assertFalse(dst.exists())


if __name__ == '__main__':
    unittest.main()
