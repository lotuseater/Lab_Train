"""Offline training-candidate metric audit; never construct model inputs here."""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path

LABELS = {'bounce', 'pass'}


def index(rows, label_fn):
    result = {}
    for row in rows:
        key = row.get('id')
        if not isinstance(key, str) or not key or key in result:
            raise ValueError(f'invalid or duplicate id: {key!r}')
        labels = label_fn(row)
        if (not isinstance(labels, list) or not labels
                or any(not isinstance(x, str) or x not in LABELS for x in labels)
                or len(set(labels)) != len(labels)):
            raise ValueError(f'invalid labels: {key}')
        result[key] = frozenset(labels)
    return result


def evaluate(gold, predictions):
    gold = list(gold)
    expected = index(gold, lambda r: r['target']['acceptable_identity_transitions'])
    actual = index(predictions, lambda r: r.get('labels'))
    if expected.keys() != actual.keys():
        raise ValueError(f'missing={sorted(expected.keys()-actual.keys())}; extra={sorted(actual.keys()-expected.keys())}')
    groups = defaultdict(list)
    for row in gold:
        groups[row['group']].append(row['id'])
    if not groups or any(Counter(expected[k] for k in ids) != Counter([frozenset(LABELS), frozenset({'bounce'}), frozenset({'pass'})]) for ids in groups.values()):
        raise ValueError('expected one ambiguous and two distinct singleton rows per group')
    ambiguous = [k for k in expected if len(expected[k]) == 2]
    distinct = [k for k in expected if len(expected[k]) == 1]
    def metric(count, total):
        return {'count': count, 'total': total, 'rate': count / total}
    return {
        'coverage': metric(sum(expected[k] <= actual[k] for k in expected), len(expected)),
        'exact': metric(sum(expected[k] == actual[k] for k in expected), len(expected)),
        'false_singleton': metric(sum(len(actual[k]) == 1 for k in ambiguous), len(ambiguous)),
        'correct_singleton': metric(sum(expected[k] == actual[k] for k in distinct), len(distinct)),
        'joint_group': metric(sum(all(expected[k] == actual[k] for k in ids) for ids in groups.values()), len(groups)),
    }


def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('predictions', help='JSONL: id and labels (nonempty array)')
    parser.add_argument('--gold', default=str(Path(__file__).with_name('train.jsonl')))
    args = parser.parse_args()
    print(json.dumps(evaluate(read_jsonl(args.gold), read_jsonl(args.predictions)), indent=2))
