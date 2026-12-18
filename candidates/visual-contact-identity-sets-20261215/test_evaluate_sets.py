import unittest
from pathlib import Path
from evaluate_sets import evaluate, read_jsonl


class Metrics(unittest.TestCase):
    def setUp(self):
        self.gold = read_jsonl(Path(__file__).with_name('train.jsonl'))

    def predictions(self, labels=None):
        return [dict(id=r['id'], labels=labels if labels is not None else r['target']['acceptable_identity_transitions']) for r in reversed(self.gold)]

    def check_counts(self, predictions, counts):
        result = evaluate(self.gold, predictions)
        self.assertEqual([result[k]['count'] for k in ('coverage', 'exact', 'false_singleton', 'correct_singleton', 'joint_group')], counts)
        self.assertEqual([result[k]['total'] for k in ('coverage', 'exact', 'false_singleton', 'correct_singleton', 'joint_group')], [480,480,160,320,160])

    def test_oracle(self):
        self.check_counts(self.predictions(), [480,480,0,320,160])

    def test_both(self):
        self.check_counts(self.predictions(['pass','bounce']), [480,160,0,0,0])

    def test_singletons(self):
        for label in ('bounce','pass'):
            self.check_counts(self.predictions([label]), [160,160,160,160,0])

    def test_invalid(self):
        p = self.predictions()
        for bad in (p[:-1], p+[p[0]], p+[dict(id='extra', labels=['pass'])], [dict(id='extra', labels=['pass'])]+p[1:]):
            with self.assertRaises(ValueError):
                evaluate(self.gold, bad)
        for labels in ([], ['other'], ['pass','pass'], 'pass', [None]):
            with self.assertRaises(ValueError):
                evaluate(self.gold, [dict(id=p[0]['id'], labels=labels)]+p[1:])


if __name__ == '__main__':
    unittest.main()
