"""One optional reader training arm at a time. Keep official evaluation outside the mix."""
import gzip
import hashlib
import json
import runpy

from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parent.parent
old = root/'reasoning-g3-polarity-20261230'
rotate = root/'reasoning-position-13410'
refresh = root/'reasoning-formal-refresh-20261230/data'
parse = runpy.run_path(str(old/'verify.py'))['parse']


def read(path):
    with gzip.open(path) as stream:
        return list(map(json.loads,stream))


def save(name,rows):
    with open(name+'.jsonl.gz','wb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as out:
        for r in rows:
            out.write((json.dumps(r,ensure_ascii=False)+'\n').encode())


def world(r):
    return tuple(sorted(r['formal'].split(' =>')[0].split('; ')))


def template_keys(rows):
    return {(op,t) for row in rows for op,t,*_ in row['wording']['templates']}


def clauses(row):
    raw = row['prompt'].encode()
    ends = row['statement_ends']
    return [raw[a:b].strip() for a,b in zip([0]+ends[:-1],ends,strict=True)]


def build():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    if any(Path.cwd().glob("*.jsonl.gz")):
        raise FileExistsError("Use empty scratch to protect existing splits")
    pools = dict(plain=read(old/'data/plain-train.jsonl.gz'),
                 cross=read(old/'data/crossed-train.jsonl.gz'),
                 rotate=read(rotate/'plain.jsonl.gz'),both=read(rotate/'crossed.jsonl.gz'))
    families = defaultdict(dict)
    for r in pools['plain']:
        families[r['family']][r['world_id']] = True
    assert len(families)==6 and all(len(g)==36 for g in families.values())
    held = {w for g in families.values() for w in list(g)[-4:]}
    bank = refresh/'train.jsonl.gz'
    assert hashlib.sha256(bank.read_bytes()).hexdigest()=='b81b3009d821f102a33b2e2e836a2564e62f4f90009836c7e22b39c99ffc196b'
    candidates = [r for r in read(bank) if r.get('split')=='train' and r['subject']=='logic' and 6<=len(r['statement_ends'])<=8]
    candidates.sort(key=lambda r:hashlib.sha256(r['prompt'].encode()).digest())
    background = candidates[:256]
    transfer = [r for r in read(refresh/'words.jsonl.gz') if r['subject']=='logic']
    assert len(transfer)==86
    assert not template_keys(transfer) & template_keys(background)
    for key in ('who','trait'):
        def vocab(rows):
            return {args[key] for row in rows for _,args in row['statements'] if key in args}
        assert len(vocab(transfer))==60 and vocab(transfer)<=vocab(background)
    for a,b in zip(pools['plain'],pools['rotate'],strict=True):
        assert a['world_id']==b['world_id'] and world(a)==world(b)
        assert sorted(clauses(a))==sorted(clauses(b))
    save('transfer',transfer)
    tests = transfer.copy()
    for key,rows in pools.items():
        panel = [r for r in rows if r['world_id'] in held]
        assert len(panel)==96
        tests.extend(panel)
        save(key,panel)
    for a,b in [('plain','cross'),('rotate','both')]:
        for facts in (0,1):
            for rules in (0,1):
                name = f'm{int(a=="rotate")}{facts}{rules}'
                train = []
                for left,right in zip(pools[a],pools[b],strict=True):
                    assert left['id']==right['id'] and left['formal']==right['formal']
                    if left['world_id'] in held:
                        continue
                    # Source fact-only worlds vary facts. In rule worlds context facts are fixed.
                    is_rule = left['family'].startswith('rule-')
                    for (op,_),x,y in zip(left['statements'],clauses(left),clauses(right),strict=True):
                        if x!=y:
                            assert op in (('r_if','r_ifnot') if is_rule else ('r_fact','r_not'))
                    row = right if (rules if is_rule else facts) else left
                    parse(row)
                    train.append(row)
                if facts and not rules:
                    save('n'+name[1:]+'_fit',train)
                train.extend(background)
                assert len({r['prompt'] for r in train})==1024
                assert len(train)==1024 and all(r['split']=='train' for r in train)
                assert not set(map(world,train)) & set(map(world,tests))
                assert not {r['prompt'] for r in train} & {r['prompt'] for r in tests}
                save(name+'_fit',train)


if __name__=='__main__':
    build()
