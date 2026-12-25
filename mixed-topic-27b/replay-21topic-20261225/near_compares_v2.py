# Rows of replay-21topic-20261225 near a row the compares read, v2 (review; Hope 2528, literature 2541).
# Usage: python3 -B near_compares_v2.py FIXTURES_DIR [--selftest]
# Rule: text lowercased, every run of non-word characters one space. (1) A replay row whose normalised prompt, or prompt and
# response, equals a compare row's is near. (2) Runs of 13 words: a run found in 3 or more compare rows is the
# compares' own template (a family's instructions) and is not counted; nothing is dropped for being common in the replay
# set, so a passage copied any number of times still counts. A replay row is near when it shares 10 or more other runs
# with one compare row. (3) Every row of a group holding a near row is listed. The compare rows' own ids are left out
# by the existing exclusion.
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
    passage=' '.join(f'w{i}' for i in range(24))   # 24 words: 12 distinct 13-word runs (Hope 2528)
    comp=[{'id':'c','prompt':'question one '+passage,'text':''}]
    for copies in (19,20,21):
        rep=[{'id':f'r{k}','group_id':f'g{k}','prompt':'other words '+passage,'response':'x'} for k in range(copies)]
        assert len(near_rows(comp,rep))==copies, copies
    sib=[{'id':'s','group_id':'g','prompt':'question two '+' '.join(f'v{i}' for i in range(24)),'response':'x'}]
    assert not near_rows(comp,sib)
    print('selftest: 19, 20 and 21 copies of a shared passage are all near; an unrelated row is not')
if __name__=='__main__':
    selftest()
    if '--selftest' in sys.argv: sys.exit()
    F=sys.argv[1].rstrip('/')+'/'
    sets={k:[json.loads(l) for l in open(F+k+'.jsonl') if l.startswith('{')] for k in ('general_text_lab_train','eval_panel_v1')}
    rows=[json.loads(l) for l in gzip.open('train.jsonl.gz','rt')]
    near=set()
    for k,c in sets.items():
        n=near_rows(c,rows); print(k,'near replay rows',len(n)); near|=n
    own={x['id'] for c in sets.values() for x in c}
    groups={rows[j]['group_id'] for j in near}
    drop=sorted(r['id'] for r in rows if r['group_id'] in groups and r['id'] not in own)
    out='replay-21topic-near-compares-v2.jsonl'; open(out,'w').write(''.join(json.dumps({'id':i})+'\n' for i in drop))
    sha=hashlib.sha256(open(out,'rb').read()).hexdigest()
    print(json.dumps({'sha256':sha,'rows':len(drop),'near_rows':len(near),'groups':len(groups)}))
