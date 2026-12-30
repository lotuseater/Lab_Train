"""Reduce the existing C++ Qwen TextReader output, whole pack or disjoint shards."""
from collections import Counter
from pathlib import Path
import json
import sys
from build import HERE, EXTRA, TRAIN, digest, check


def totals(rows):
    result = Counter()
    for row in rows:
        peak = max(result['max_uncut_tokens'], row['max_uncut_tokens'])
        result.update(row)
        result['max_uncut_tokens'] = peak
    return dict(result)


def audit(paths):
    readers = [json.loads(Path(path).read_text()) for path in paths]
    grouped = {k: totals(part[k] for part in readers if k in part)
               for k in set().union(*(part.keys() for part in readers))}
    limited = json.loads((EXTRA / 'TOKEN-AUDIT.json').read_text())['limited']['topics']
    # The capped input omits the excluded singletons entirely.
    for name, stats in limited.items():
        stats['rows'] -= stats['excluded']
        stats['excluded'] = 0
        check(grouped[name] == stats, name)
    extra = totals(grouped[k] for k in limited)
    base = totals(grouped[k] for k in grouped if k not in limited)
    check(extra['rows'] == 1790 and extra['answer_tokens_kept'] == 7168, 'curriculum')
    check(base['rows'] == 96507 and base['excluded'] == 6999 and not base['skipped'], 'control')
    return dict(combined=totals(grouped.values()), bridge=extra, original=base)


if __name__ == '__main__':
    left, right = sys.argv[1:], []
    idx = left.index('--512')
    left, right = left[:idx], left[idx + 1:]
    report = {'pack': digest(HERE / 'data' / TRAIN),
              'tokenizer_sha256': '5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42',
              '160': audit(left), '512': audit(right)}
    print(json.dumps(report, indent=2, sort_keys=True))
