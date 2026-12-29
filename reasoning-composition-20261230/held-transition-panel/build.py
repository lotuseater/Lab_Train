"""Reproducible finite-state composition bank; all data is original synthetic."""
import collections, gzip, hashlib, itertools, json, random, sys
from pathlib import Path
SEED=123004
TABLES=['Cedar','Maple','Birch','Linden','Alder','Willow','Hazel','Elm','Rowan','Ash','Spruce','Poplar']
OPS=['ka','me','ri','so','te','vu']
STATES=[f'N{i:02}' for i in range(32)]
LANGS=['en','uk']
DEPTHS=[2,4,8]
def prompt(world,start,seq,lang,atomic=False,probe=False):
    text=', '.join(seq)
    if lang=='en':
        if atomic:
            return (f'Table {world}: which state follows {start} under the single operation {seq[0]}?' if probe else f'In transition table {world}, apply {seq[0]} to state {start}. Give the resulting state.')+'\nAnswer:'
        return f'In transition table {world}, start at {start}. Apply operations {text}, in the listed order. Give the final state.\nAnswer:'
    if atomic:
        return (f'Таблиця {world}: який стан слідує за {start} після єдиної операції {seq[0]}?' if probe else f'У таблиці переходів {world} застосуйте {seq[0]} до стану {start}. Вкажіть отриманий стан.')+'\nВідповідь:'
    return f'У таблиці переходів {world} почніть зі стану {start}. Застосуйте операції {text} у вказаному порядку. Вкажіть кінцевий стан.\nВідповідь:'
def run(table,start,seq):
    trace=[start]; masks=[]
    for op in seq:
        e=table[op][trace[-1]]; trace.append(e['target']); masks.append(e['class'])
    return trace,masks
def row(w,id,group,split,kind,start,seq,lang,table,arm=None,probe=False):
    trace,masks=run(table,start,seq)
    d=dict(id=hashlib.sha256(id.encode()).hexdigest()[:16],group_id=group,world_id=w,split=split,language=lang,kind=kind,prompt=prompt(w,start,seq,lang,kind=='atomic',probe),answer=trace[-1],start=start,operations=seq,trace=trace,edge_classes=masks,depth=len(seq),licence='lab-generated',arm=arm)
    return d
def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(SEED); tables={}; files=collections.defaultdict(list)
    for w in TABLES:
        t={}
        for op in OPS:
            targets=rng.sample(STATES,len(STATES)); classes=rng.sample(STATES,len(STATES))
            t[op]={s:{'target':d,'class':'dev-only' if s in classes[:4] else 'held-only' if s in classes[4:8] else 'chain'} for s,d in zip(STATES,targets)}
        tables[w]=t
        used=set()
        for op,s in itertools.product(OPS,STATES):
            group=f'{w}/atom/{s}/{op}'
            for lang in LANGS:
                files['train-atomic'].append(row(w,group+'/'+lang,group,'train','atomic',s,[op],lang,t))
                cl=t[op][s]['class']
                if cl!='chain':
                    split=cl.split('-')[0];g=group+'/probe'
                    files[split+'-atomic'].append(row(w,g+'/'+lang,g,split,'atomic',s,[op],lang,t,probe=True))
        # Pair held chains first; each contains exactly one reserved edge,
        # a control has only known-chain-class edges, same operation tuple.
        for split in ['dev','held']:
            desired=split+'-only'
            for depth in DEPTHS:
                for j in range(24):
                    # Balance all designated transition positions exactly per depth.
                    pos=j%depth
                    for attempt in range(100000):
                        seq=[rng.choice(OPS) for _ in range(depth)]; s=rng.choice(STATES)
                        trace,mask=run(t,s,seq)
                        if mask[pos]!=desired or mask.count(desired)!=1 or any(x!='chain' and x!=desired for x in mask):continue
                        if (s,tuple(seq)) in used:continue
                        # No same initial/trajectory/control answer under a permutation composition.
                        opts=[c for c in STATES if c!=s and (c,tuple(seq)) not in used and set(run(t,c,seq)[1])=={'chain'}]
                        if not opts:continue
                        c=rng.choice(opts);used.update([(s,tuple(seq)),(c,tuple(seq))]);break
                    else:raise RuntimeError((w,split,depth,pos))
                    group=f'{w}/{split}/{depth}/{j:02}'
                    for arm,start in [(desired,s),('chain',c)]:
                        for lang in LANGS:
                            files[split+'-chain'].append(row(w,group+'/'+arm+'/'+lang,group,split,'chain',start,seq,lang,t,arm))
        # Explicit chain-only training. No use of reserved edges, no seen eval chain.
        for depth in DEPTHS:
            for j in range(96):
                for attempt in range(100000):
                    seq=[rng.choice(OPS) for _ in range(depth)];s=rng.choice(STATES)
                    if (s,tuple(seq)) not in used and set(run(t,s,seq)[1])=={'chain'}:
                        used.add((s,tuple(seq)));break
                else:raise RuntimeError((w,depth,j))
                group=f'{w}/train/{depth}/{j:02}'
                for lang in LANGS:files['train-chain'].append(row(w,group+'/'+lang,group,'train','chain',s,seq,lang,t))
        # Enforce actual exposure for every ordinary-chain edge, not merely its class.
        exposed={(st,op) for r in files['train-chain'] if r['world_id']==w for st,op in zip(r['trace'],r['operations'])}
        remaining={(st,op) for op in OPS for st in STATES if t[op][st]['class']=='chain'}-exposed
        for n,(st,op) in enumerate(sorted(remaining)):
            if (st,op) in exposed:continue
            candidates=[]
            for s in STATES:
                for seq in itertools.product(OPS,repeat=2):
                    tr,mask=run(t,s,seq)
                    if (s,seq) not in used and set(mask)=={'chain'} and (st,op) in set(zip(tr,seq)):
                        candidates.append((s,seq))
            if not candidates:raise RuntimeError(('unexposed ordinary edge',w,st,op))
            s,seq=rng.choice(candidates);used.add((s,seq));tr,_=run(t,s,seq);exposed.update(zip(tr,seq))
            group=f'{w}/train/coverage/{n:02}'
            for lang in LANGS:files['train-chain'].append(row(w,group+'/'+lang,group,'train','chain',s,list(seq),lang,t))
        assert all((st,op) in exposed for op in OPS for st in STATES if t[op][st]['class']=='chain')
    (out/'TABLES.json').write_text(json.dumps(tables,sort_keys=True,separators=(',',':'))+'\n')
    def write(name,rs):
        b=b''.join((json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode() for r in rs)
        raw=gzip.compress(b,mtime=0,compresslevel=9);p=out/(name+'.jsonl.gz');p.write_bytes(raw)
        manifest[p.name]=dict(rows=len(rs),groups=len({r['group_id'] for r in rs}),sha256=hashlib.sha256(raw).hexdigest())
    manifest={}
    for name,rs in sorted(files.items()):
        if name.startswith('train'):write(name,rs)
        else:
            write(name+'-key',rs)
            write(name+'-input',[{k:r[k] for k in ('id','group_id','world_id','split','language','kind','prompt','depth')} for r in rs])
    (out/'MANIFEST.json').write_text(json.dumps({'seed':SEED,'purpose':'atomic facts taught for all edges; dev/held edges withheld from chain training only','table_sha256':hashlib.sha256((out/'TABLES.json').read_bytes()).hexdigest(),'files':manifest},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(sys.argv[1])
