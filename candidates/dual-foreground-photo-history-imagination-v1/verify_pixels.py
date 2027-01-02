import argparse, json, gzip, hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from collections import defaultdict
p=argparse.ArgumentParser()
p.add_argument("src",type=Path);p.add_argument("out",type=Path);args=p.parse_args()
def rows(n):return [json.loads(l) for l in gzip.decompress((args.out/(n+'.jsonl.gz')).read_bytes()).splitlines()]
by=defaultdict(list)
for f in rows('frames'):
    raw=(args.out/'frames'/(f['id']+'.png')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==f['png_sha256']
    a=np.asarray(Image.open(args.out/'frames'/(f['id']+'.png')).convert('RGB'))
    assert hashlib.sha256(a.tobytes()).hexdigest()==f['id']
    by[f['photo_id']].append((f,a))
for source in rows('source-audit'):
    group=by[source['world']]
    clean=next(a for f,a in group if f['role']=='clean')
    raw=np.asarray(Image.open(args.src/source['source_image']).convert('RGB'))
    h,w=raw.shape[:2];ox,oy=(448-w)//2,(448-h)//2
    assert np.array_equal(raw,clean[oy:oy+h,ox:ox+w])
    for f,a in group:
        if f['role']!='marker':continue
        x,y=source['points'][f['option']]
        d=(a!=clean).any(2);allowed=np.zeros((448,448),bool)
        allowed[max(0,y-8):y+9,max(0,x-8):x+9]=True
        assert d.any() and not (d&~allowed).any() and not d[y,x]
print(f"{len(by)} untouched clean frames and {2*len(by)} localized marker edits verified")
