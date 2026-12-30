from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'reasoning-glue-bridge-20261230-semantic'))
from prepare import build, panels

for panel in panels[1:]:
    rows = list(build(7810, 256, panel))
    assert len(set(rows)) == 512
    (root / (panel+'.tsv')).write_text('\n'.join(rows)+'\n')

def read(panel):
    return [line.split('\t') for line in (root / (panel+'.tsv')).read_text().splitlines()]

for panel in panels[1:]:
    rows = read(panel)
    old = (Path(sys.path[0]) / ('confirm_'+panel+'.tsv')).read_text().splitlines()
    assert not set(old).intersection('\t'.join(row) for row in rows)
    for a,b in zip(rows[::2], rows[1::2]):
        assert a[-1] == b[-1] and a[0] != b[0]
        assert a[1:5] == b[3:5]+b[1:3]
        assert len(set(a[1:5])) == 4 and len(a[-1].split()) <= 24
for a,b in zip(read('chain'), read('swap')):
    x,y = a[-1].split(), b[-1].split()
    x[1],x[6] = x[6],x[1]
    assert x == y and a[0] == b[0] and a[1:5] == b[3:5]+b[1:3]
