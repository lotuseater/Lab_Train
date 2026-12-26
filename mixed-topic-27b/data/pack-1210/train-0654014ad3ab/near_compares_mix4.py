# Rows of pack-1210/train-0654014ad3ab (the mix4 replay pack, 102,021 rows) near a row the compares read: the same rule
# as replay-21topic-20261225/near_compares_v2.py (review; Hope 2528, literature 2541; gluetrain 3650). mix4 rows carry no
# group_id, so each row is its own group. Usage: python3 -B near_compares_mix4.py FIXTURES_DIR [--selftest]
import json,gzip,re,collections,hashlib,sys
norm=lambda s: re.sub(r'\W+',' ',s.lower()).strip()
def runs(s,n=13):
    w=norm(s).split(); return {hashlib.blake2b(' '.join(w[i:i+n]).encode(),digest_size=8).digest() for i in range(max(0,len(w)-n+1))}
def near_rows(compares, replay):
    own={x['id'] for x in compares}
    cr=[runs(x.get('prompt','')+' '+x.get('text','')) for x in compares]
    cdf=collections.Counter(h for g in cr for h in g); tmpl={h for h,c in cdf.items() if c>=3}
    owner=collections.defaultdict(list)
    for i,g in enumerate(cr):
        for h in g-tmpl: owner[h].append(i)
    exact={norm(x.get('prompt','')) for x in compares}|{norm(x.get('text','')) for x in compares if x.get('text')}
    near=set()
    for j,r in enumerate(replay):
        if r['id'] in own: continue
        if norm(r['prompt']) in exact or norm(r['prompt']+' '+r.get('response','')) in exact: near.add(j); continue
        c=collections.Counter(i for h in runs(r['prompt']+' '+r.get('response','')) for i in owner.get(h,()))
        if c and max(c.values())>=10: near.add(j)
    return near
def selftest():
    passage=' '.join(f'w{i}' for i in range(24))
    comp=[{'id':'c','prompt':'question one '+passage,'text':''}]
    for copies in (19,20,21):
        rep=[{'id':f'r{k}','prompt':'other words '+passage,'response':'x'} for k in range(copies)]
        assert len(near_rows(comp,rep))==copies, copies
    assert not near_rows(comp,[{'id':'s','prompt':'question two '+' '.join(f'v{i}' for i in range(24)),'response':'x'}])
    assert near_rows(comp,[{'id':'e','prompt':'Question ONE, '+passage+'!','response':''}])   # same normalised prompt
    assert not near_rows(comp,[{'id':'c','prompt':'question one '+passage,'response':''}])   # a compare's own id: left to its own exclusion
    print('selftest: 19, 20 and 21 copies near; unrelated row not; same normalised prompt near; own id left out')
if __name__=='__main__':
    selftest()
    if '--selftest' in sys.argv: sys.exit()
    F=sys.argv[1].rstrip('/')+'/'
    sets={k:[json.loads(l) for l in open(F+k+'.jsonl') if l.startswith('{')] for k in ('general_text_lab_train','eval_panel_v1')}
    rows=[json.loads(l) for l in gzip.open('train.jsonl.gz','rt')]
    near=set(); by={}
    for k,c in sets.items():
        n=near_rows(c,rows); by[k]=len(n); print(k,'near replay rows',len(n)); near|=n
    drop=sorted(rows[j]['id'] for j in near)
    out='pack-1210-near-compares.jsonl'; open(out,'w').write(''.join(json.dumps({'id':i})+'\n' for i in drop))
    sha=hashlib.sha256(open(out,'rb').read()).hexdigest()
    topics=collections.Counter(rows[j]['topic'] for j in near)
    man={'file':out,'sha256':sha,'rows':len(drop),'by_compare':by,'by_topic':dict(topics),'set':'mixed-topic-27b/data/pack-1210/train-0654014ad3ab/train.jsonl.gz',
         'set_sha256':hashlib.sha256(open('train.jsonl.gz','rb').read()).hexdigest(),
         'compares':{k:hashlib.sha256(open(F+k+'.jsonl','rb').read()).hexdigest() for k in sets},
         'rule':'as replay-21topic near_compares_v2: same normalised prompt (or prompt and response), or 10+ shared 13-word runs with one compare row, leaving out only runs found in 3+ compare rows; each row its own group (mix4 has no group_id); compare ids left to their own exclusion',
         'by':'review, board 3624/3650'}
    json.dump(man,open('pack-1210-near-compares.manifest.json','w'),indent=1)
    print(json.dumps({k:man[k] for k in ('sha256','rows','by_compare','by_topic')}))
