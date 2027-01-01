"""Counterbalance clause position inside the existing paired polarity arms."""
import gzip
import hashlib
import json
import runpy
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent
src = root.parent/'reasoning-g3-polarity-20261230'
parse = runpy.run_path(str(src/'verify.py'))['parse']
pins = {
    'plain': '2c7a35b77cd2dcedc6c0780aed3ea324eb1ce7e490e8cba9507514529850773e',
    'crossed': 'c033346b2e5089da5c808e6865d6b33910e9cc040587a57f097627a7f0c27a1b',
}


def rotate(r, offset):
    parse(r)
    ends = r['statement_ends']
    raw = r['prompt'].encode()
    chunks = [raw[a:b].strip() for a,b in zip([0]+ends[:-1],ends,strict=True)]
    order = [(i+offset)%len(ends) for i in range(len(ends))]
    new = b''
    positions = []
    for i in order:
        new += (b' ' if new else b'') + chunks[i]
        positions.append(len(new))
    assert len(new)==ends[-1]
    records = r['formal'].split('; ')
    assert len(records)==len(ends)+1
    out = dict(r, id='pos13410/'+r['id'], prompt=(new+raw[ends[-1]:]).decode(),
               statements=[r['statements'][i] for i in order], statement_ends=positions,
               formal='; '.join([records[i] for i in order]+[records[-1]]))
    parse(out)
    return out


reference = []
for arm,pin in pins.items():
    blob = (src/'data'/f'{arm}-train.jsonl.gz').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==pin
    rows = list(map(json.loads,gzip.decompress(blob).splitlines()))
    assert len(rows)==864 and all(r['split']=='train' for r in rows)
    by_family = {}
    result = []
    counts = Counter()
    for r in rows:
        worlds = by_family.setdefault(r['family'],{})
        offset = worlds.setdefault(r['world_id'],len(worlds)) % len(r['statements'])
        item = rotate(r,offset)
        result.append(item)
        for j,(op,_) in enumerate(item['statements']):
            if op in ('r_if','r_ifnot'):
                counts[r['family'],r['wording']['language'],op,j]+=1
    assert len(counts)==48 and set(counts.values())=={18}
    assert len({r['prompt'] for r in result})==len({r['id'] for r in result})==864
    fields = [(r['id'],r['formal'],r['answer'],r['world_id']) for r in result]
    if reference:
        assert fields==reference
    reference=fields
    path=root/f'{arm}.jsonl.gz'
    payload=b''.join((json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n').encode() for r in result)
    with path.open('wb') as stream, gzip.GzipFile(filename='',fileobj=stream,mode='wb',mtime=0) as gz:
        gz.write(payload)
    print(hashlib.sha256(path.read_bytes()).hexdigest(),path.name)
