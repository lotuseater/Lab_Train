"""English surface markers in the Native proof-varied training bank and candidate."""
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent.parent
paths = [
    root/'reasoning-formal-refresh-20261230/data/train.jsonl.gz',
    root/'reasoning-g3-background-20261231/data/train.jsonl.gz',
    *sorted(root.glob('reasoning-g3-proof-locality-20270101/data/train-*.jsonl.gz')),
    root/'reasoning-glue-direction-20270101/b2/varied/train.jsonl.gz',
]
digest = hashlib.sha256(b''.join(p.read_bytes() for p in paths)).hexdigest()
assert digest == '63931c15ca0aa7206b1708415d16f012329972b1880e94f15a981b03c3ba5715'
cue = re.compile(r'\b(?:not|no|never|without|neither|nor|cannot|nobody|nothing)\b', re.I)
for group in [paths[:1], paths[1:], [root/'reasoning-position-13410/crossed.jsonl.gz']]:
    counts = Counter()
    for path in group:
        with gzip.open(path) as stream:
            for line in stream:
                r = json.loads(line)
                if r['subject'] != 'logic':
                    continue
                if r.get('language', r.get('wording', {}).get('language','en')) != 'en':
                    continue
                raw = r['prompt'].encode()
                a = 0
                ops = re.findall(r'\b(r_\w+)\(', r['formal'])
                for i,(op,b) in enumerate(zip(ops,r['statement_ends'],strict=True)):
                    s = raw[a:b].decode()
                    a = b
                    if op not in ['r_if','r_ifnot']:
                        continue
                    loc = 'first' if i==0 else 'later'
                    counts[op,loc] += 1
                    if '?' in s:
                        counts[op,loc,'?'] += 1
                    if len(cue.findall(s)) >= 2:
                        counts[op,loc,'two'] += 1
    print(counts)
