"""Match number of statements and fact signs while balancing unary implications."""
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import sys

root = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'reasoning-mix-13447'))
from build import read, save, world, template_keys, refresh


def signature(row):
    c = Counter(op for op,_ in row['statements'])
    return (len(row['statements']), c['r_fact'],c['r_not'],c['r_and'])


def main():
    source = Path(sys.argv[1])
    bank = source/'train.jsonl.gz'
    if not __debug__ or Path('train.jsonl.gz').exists():
        raise RuntimeError('Use empty scratch and enable assertions')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(bank)=='4ee15e89fd74b5fa56e41cbdc489ee4d5873d3f36877a97d17f1466ef0883a0a'
    assert sha(refresh/'train.jsonl.gz')=='b81b3009d821f102a33b2e2e836a2564e62f4f90009836c7e22b39c99ffc196b'
    rows = read(bank)
    groups = defaultdict(list)
    for r in read(refresh/'train.jsonl.gz'):
        if r.get('split')=='train' and r['subject']=='logic' and 6<=len(r['statement_ends'])<=8:
            groups[signature(r)].append(r)
    for pool in groups.values():
        pool.sort(key=lambda r:hashlib.sha256(r['prompt'].encode()).digest())
    # Greedily minimize cumulative sign imbalance in the ordered stream, preserving training
    # order and the marginal counts of facts and conjunctions at each draw.
    delta = 0
    train = rows[:768]
    for r in rows[768:]:
        key = signature(r)
        pool = groups[key]
        def gap(x):
            return sum((op=='r_if')-(op=='r_ifnot') for op,_ in x['statements'])
        i = min(range(len(pool)),key=lambda i:abs(delta+gap(pool[i])))
        new = pool.pop(i)
        delta += gap(new)
        train.append(new)
    assert len(train)==len({r['prompt'] for r in train})==1024
    assert all(signature(a)==signature(b) for a,b in zip(train,rows,strict=True))
    assert all(r['split']=='train' for r in train)
    pins = {p:h for h,p in (line.split() for line in
            (root/'reasoning-mix-13447/SHA256SUMS').read_text().splitlines())}
    hashes = {}
    for s in ('plain','rotate','cross','both','transfer'):
        name = s+'.jsonl.gz'
        hashes[s] = sha(source/name)
        assert hashes[s]==pins[name]
        test = read(source/name)
        assert not set(map(world,train)) & set(map(world,test))
        assert not {r['prompt'] for r in train} & {r['prompt'] for r in test}
        if s=='transfer':
            assert not template_keys(test) & template_keys(train[768:])
    save('train',train)
    for subset in (rows[768:],train[768:]):
        print(sorted(Counter(op for r in subset for op,_ in r['statements']).items()))
    print('unchanged',sum(a==b for a,b in zip(rows[768:],train[768:])))
    hashes['train'] = sha(Path('train.jsonl.gz'))
    assert hashes['train']=='72abc5b94e03c2864bc36f0ea85300a98bd2c15f78d57fcb3ac9b591a7a38df4'
    print(hashes['train'])


if __name__=='__main__':
    main()
