import gzip,json,collections,pathlib,hashlib
P=pathlib.Path
def read(p):return [json.loads(x) for x in gzip.open(p,'rt')]
ps=[]; histories=[{},{}]
for d in sorted(P('held48').glob('shard-*')):
    ps+=read(d/'prompts.jsonl.gz')
    for h,f in zip(histories,['history.jsonl.gz','history-pruned.jsonl.gz']):
        h.update((r['id'],r['history']) for r in read(d/f))
def predict(h):
    a={}
    for e in h['events']:
        if e['episode']>h['observed_at']:break
        if e['op']=='put':a[e['support']]=e
        else:del a[e['support']]
    vals={};ev=[];conf=[]
    for e in a.values():
        if not e['from']<=h['valid_at']<e['until']:continue
        _,rid,_,field,_,source,op,*tail=e['text'].split()
        if field.startswith('U'):continue
        if op=='confirms': conf.append((rid,field,tail[0],int(tail[-1])));continue
        assert field not in vals
        vals[field]=(rid,int(tail[0]) if op=='value' else 0);ev.append(rid)
    for rid,f,target,value in conf:
        assert vals[f]==(target,value);ev.append(rid)
    total=vals['R'][1];eq=[]
    for op,f in [('*','N'),('+','X'),('-','D'),('*','B')]:
        if f not in vals:continue
        v=vals[f][1];n=total*v if op=='*' else total+v if op=='+' else total-v
        eq.append(f'{total} {op} {v} = {n}');total=n
    return total,tuple(sorted(ev)),tuple(eq)
pred=[{i:predict(h) for i,h in hs.items()} for hs in histories]
assert pred[0]==pred[1]
# Gold accessed only after panel + predictions have been fixed.
assert hashlib.sha256(P('key.jsonl.gz').read_bytes()).hexdigest()=='57c413cdb9cbdffbca1bd22211c40a3f2f2d5cc5d6d21fa86e12b03ee81928ea'
gold={x['id']:(x['answer'],tuple(x['evidence']),tuple(x['equations'])) for x in read('key.jsonl.gz')}
for name,pp in zip(['symbolic full','symbolic pruned'],pred):
    print(name,'answer/support/steps/full',*[sum(p[j]==gold[i][j] for i,p in pp.items()) for j in range(3)],sum(p==gold[i] for i,p in pp.items()))
groups=collections.defaultdict(list)
for p in ps:groups[p['prompt']].append(gold[p['id']])
print('unique prompt multiplicity',collections.Counter(map(len,groups.values())))
for j in range(4):
    key=lambda a:a[j] if j<3 else a
    best=sum(max(collections.Counter(key(a) for a in g).values()) for g in groups.values())
    ambiguous=sum(len({key(a) for a in g})>1 for g in groups.values())
    print('no-memory deterministic finite-panel ceiling',j,best,'of',len(ps),'ambiguous prompt groups',ambiguous)
