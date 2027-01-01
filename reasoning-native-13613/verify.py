import gzip
import json
import subprocess
import sys
from pathlib import Path

assert __debug__
root, solver = sys.argv[1:]
seen = set()
for split in ('direct', 'front', 'novel', 'missing', 'contrast', 'partial'):
    with gzip.open(Path(root)/(split+'.jsonl.gz')) as f:
        rows = list(map(json.loads, f))
    assert len(rows) == 64
    for r in rows:
        assert r['prompt'] not in seen
        seen.add(r['prompt'])
        t = r['prompt'].encode()
        assert all(t[i-1] == 46 for i in r['statement_ends']) and t[r['question_end']-1] == 63
    out = subprocess.check_output([solver], input=''.join(r['formal']+'\n' for r in rows), text=True)
    assert out.splitlines() == [r['answer'] for r in rows]
for path in Path(root).glob('*.jsonl.gz'):
    if path.name.split('.')[0] not in ('direct', 'front', 'novel', 'missing', 'contrast', 'partial'):
        with gzip.open(path) as f:
            assert not seen.intersection(json.loads(line)['prompt'] for line in f)
print(len(seen), 'unique prompts verified')
