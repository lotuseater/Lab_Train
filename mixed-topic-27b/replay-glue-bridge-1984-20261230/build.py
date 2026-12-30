"""Build just the 1,984-row supplement. No base replay or model weights needed."""
from pathlib import Path
import collections,gzip,hashlib,importlib.util,json,random,sys

ROOT=Path(__file__).resolve().parent
FIXTURES=['general_text_lab_train','eval_panel_v1','eval_confirm_v1','eval_check_v1','eval_check_v2']
NEAR='replay-21topic-near-compares-v2.jsonl'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def lines(p):
    return [json.loads(l) for l in p.read_bytes().splitlines() if l.startswith(b'{')]
def build(prior,fixtures,near_py,out):
    plan=json.loads((prior/'PLAN.json').read_text())
    assert sha(near_py)=='7c3ac570d500fc7a912a3e9cbc4191987f0339d723251f9bdd8e3f6f80dab567'
    spec=importlib.util.spec_from_file_location('near',near_py)
    near=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(near)
    near.selftest()
    rows=[]
    for f in plan['text_train']:
        assert sha(prior/f)==plan['sha256'][f]
        for r in lines(prior/f):
            row={k:r[k] for k in ('id','group_id','topic','language','prompt','response')}
            assert row['language']=='en' and all(row.values())
            assert r['text']==row['prompt']+' '+row['response']
            # Keep paired questions intact. A common comparison sentence may
            # have one query per noun, even when the old IDs were singletons.
            if row['topic']=='language':
                stem=row['prompt'].split('. ',1)[0]
                row['group_id']='language-'+hashlib.sha256(stem.encode()).hexdigest()
            row['group_id']='gb1984/'+row['group_id']
            rows.append(row)
    random.Random(78003).shuffle(rows)
    assert len(rows)==len({r['id'] for r in rows})==len({r['prompt'] for r in rows})==1984
    out.mkdir(exist_ok=True,parents=True)
    hits=set()
    own=set()
    checks={}
    for name in FIXTURES:
        p=fixtures/(name+'.jsonl')
        refs=lines(p)
        assert refs
        own.update(r['id'] for r in refs)
        found=near.near_rows(refs,rows)
        checks[name]=dict(rows=len(refs),sha256=sha(p),near=len(found))
        hits.update(found)
    assert own.isdisjoint(r['id'] for r in rows)
    blocked={rows[i]['group_id'] for i in hits}
    drop=sorted(r['id'] for r in rows if r['group_id'] in blocked)
    (out/NEAR).write_text(''.join(json.dumps({'id':i})+'\n' for i in drop))
    train=out/'train.jsonl.gz'
    with train.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=9) as z:
        for r in rows:
            z.write((json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    assert list(map(json.loads,gzip.open(train)))==rows
    manifest=dict(source='f38837c59ba2a700b9dbb12dd2a36e0be76f19e7',lab_fixtures='9abd41a8ef407f1e49e3dcd5b3141ffb5487c15e',
        files={f:sha(prior/f) for f in plan['text_train']},checks=checks,
        rows=len(rows),groups=len({r['group_id'] for r in rows}),excluded=len(drop),blocked_groups=len(blocked),
        sha256={p.name:sha(p) for p in [train,out/NEAR]},by_topic=collections.Counter(r['topic'] for r in rows))
    (out/'MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(len(rows),manifest['groups'],len(drop),manifest['sha256'])
if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
