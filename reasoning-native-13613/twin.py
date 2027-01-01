"""Build the W72 read-only twin from the #480 held groups."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

assert __debug__
here = Path(__file__).resolve().parent
base = here.parent/'reasoning-formal-curve-20261225'/'w72'
out = Path(sys.argv[1])
out.mkdir()
seen = set()
for split in ('train', 'digits', 'held_all', 'other'):
    path = base/(split+'.jsonl.gz')
    (out/path.name).write_bytes(path.read_bytes())
    with gzip.open(path) as f:
        seen.update(json.loads(line)['prompt'] for line in f)
assert hashlib.sha256((out/'train.jsonl.gz').read_bytes()).hexdigest() == '08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd'
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, here/'build.py', tmp], check=True)
    for split, names in [('dev', ('direct','missing')), ('words', ('front','contrast')), ('long', ('novel','partial'))]:
        rows = []
        for name in names:
            with gzip.open(Path(tmp)/(name+'.jsonl.gz')) as f:
                for row in map(json.loads, f):
                    assert row['prompt'] not in seen
                    seen.add(row['prompt'])
                    row.update(index=len(rows), split=split, panel=name)
                    rows.append(row)
        assert len(rows) == 128
        data = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows).encode()
        (out/(split+'.jsonl.gz')).write_bytes(gzip.compress(data,mtime=0))
