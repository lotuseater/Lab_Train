import json, gzip, hashlib, collections, pathlib, subprocess, statistics
from audit import extract, rows, PINS
from free_panel import prompt_only, visible_count, write, sha
P=pathlib.Path
src=P('restoration.jsonl.gz')
assert sha(src.read_bytes())==PINS['restoration/held-input.jsonl.gz']
raw=list(rows(src))
def project(items):
    def line(n):return ' '.join(str(n[k]) if n[k] is not None else '-' for k in ['id','field','source','prior','op','observed','start','end','value'])
    data=''.join(str(len(x['notices']))+'\n'+'\n'.join(map(line,x['notices']))+'\n' for x in items)
    it=iter(subprocess.run(['./project'],input=data,text=True,capture_output=True,check=True).stdout.splitlines())
    out={};times=[]
    for x in items:
        count,t=map(int,next(it).split());times.append(t)
        es=[]
        for _ in range(count):
            e=next(it).split('\t');v=dict(episode=int(e[0]),support=int(e[1]),op='put' if len(e)==5 else 'withdraw')
            if len(e)==5:v.update({'from':int(e[2]),'until':int(e[3]),'text':e[4]})
            es.append(v)
        out[x['id']]=dict(episode=x['observed']+1,observed_at=x['observed'],valid_at=x['effective'],events=es,notice_sha256=sha(json.dumps(x['notices'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()))
    assert next(it,None) is None
    return out,times
def pruned(items):return [{**x,'notices':[n for n in x['notices'] if n['observed']<=x['observed']]} for x in items]
oldp=list(rows(P('prompts.jsonl.gz')));oldids={x['id'] for x in oldp};olditems=[extract(x,False) for x in raw if x['id'] in oldids]
for file,items in [('history',olditems),('pruned',pruned(olditems))]:
    expected={x['id']:x['history'] for x in rows(P(file+'.jsonl.gz'))}
    actual,_=project(items)
    assert actual==expected, (file,sum(actual[i]==expected[i] for i in expected))
print('Original #346 exact history parity: 96/96')
groups=collections.defaultdict(list)
for x in raw:
    a=x['id'].split('/')
    if a[5:]==['4','after']:groups[a[1]].append(x)
assert len(groups)==48 and all(len(g)==24 for g in groups.values())
worlds=sorted(groups,key=lambda w:(sha(w.encode()),w))
selected=[x for w in worlds for x in sorted(groups[w],key=lambda x:x['id'])]
items=[extract(x,False) for x in selected]
pan=[dict(id=x['id'],prompt=prompt_only(x['prompt'],i,x['id'].split('/')[2]),max_new_tokens=128) for x,i in zip(selected,items)]
full,tf=project(items);past,tp=project(pruned(items))
ids={x['id'] for x in pan};assert len(ids)==1152 and ids==full.keys()==past.keys()
assert all(len({(x['id'].split('/')[2],x['id'].split('/')[3],x['id'].split('/')[4]) for x in g})==24 for g in groups.values())
for train in ['train-full','train-pruned','train-absent']:
    ts=list(rows(P(train+'.jsonl.gz')))
    assert not ids.intersection(x['id'] for x in ts)
    assert not {x['prompt'] for x in pan}.intersection(x['prompt'] for x in ts)
for i in ids:
    f,p=full[i],past[i]
    assert [e for e in f['events'] if e['episode']<=f['observed_at']]==p['events']
    assert visible_count(f)==visible_count(p)
    assert all(f[k]==p[k] for k in ('episode','valid_at','observed_at'))
def bound(history,pp):return [dict(id=p['id'],prompt_sha256=sha(p['prompt'].encode()),history=history[p['id']]) for p in pp]
out=P('held48');out.mkdir(exist_ok=True)
shards=[]
for n in range(6):
    pp=pan[n*192:(n+1)*192];d=out/f'shard-{n+1:02}';d.mkdir(exist_ok=True)
    shards.append(dict(shard=d.name,worlds=worlds[n*8:(n+1)*8],rows=len(pp),prompts_sha256=write(d/'prompts.jsonl.gz',pp),history_sha256=write(d/'history.jsonl.gz',bound(full,pp)),pruned_sha256=write(d/'history-pruned.jsonl.gz',bound(past,pp))))
m=dict(schema='dated-memory-held48-v1',input_sha256=sha(src.read_bytes()),worlds=worlds,load=4,position='after',rows=len(pan),cap=128,shards=shards)
(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
cnt=collections.Counter(len(full[i]['events'])-len(past[i]['events']) for i in ids)
visible=[visible_count(full[i]) for i in ids]
print('worlds',len(worlds),'rows',len(ids),'unique prompts',len({x['prompt'] for x in pan}),'changed',sum(full[i]!=past[i] for i in ids),'removed events',sum(k*v for k,v in cnt.items()),'removed distribution',sorted(cnt.items()),'visible range',min(visible),max(visible),'visible total',sum(visible))
print('full events',sum(len(x['events']) for x in full.values()),'pruned events',sum(len(x['events']) for x in past.values()))
print('projector timing median nanoseconds (CPU only, uncontrolled)',statistics.median(tf),statistics.median(tp))
print('six shards, independent worlds, reserved generation tokens per shard',192*128,'manifest',sha((out/'manifest.json').read_bytes()))
