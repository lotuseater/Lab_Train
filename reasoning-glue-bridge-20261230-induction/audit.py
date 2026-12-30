"""Independent evaluator for the public transfer panels and text replay."""
import hashlib,json,re,sys
from collections import Counter,defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

R=Path(__file__).resolve().parent
def load(p):
    return [json.loads(l) for l in p.read_text().splitlines()]

def bindings(prompt):
    return {k:Q(x) for k,x in re.findall(r'([A-Z])=([0-9/]+)',prompt)}

def run(code,env,logic):
    stack=[]
    for w in reversed(code):
        if w in env:
            stack.append(env[w])
            continue
        x,y=stack.pop(),stack.pop()
        if logic:
            z={'*':x and y,'+':x or y,'>':int((not x) or y)}
        else:
            z={'*':x*y,'+':x+y,'>':x-y}
        stack.append(z[w])
    assert len(stack)==1
    return stack[0]

def check(row,key):
    code=key['code']
    env=bindings(row['prompt'])
    assert sorted(w for w in code if w.isalpha())==sorted(env)
    assert len(env)==key['n']
    if key['domain']!='probability':
        y=run(code,env,key['domain']=='logic')
    else:
        # Marginalize assignments instead of using the reader's recursive law.
        den=1
        for q in env.values():
            den*=q.denominator
        y=0
        for bits in product((0,1),repeat=len(env)):
            if not run(code,dict(zip(env,bits)),True):
                continue
            mass=1
            for q,b in zip(env.values(),bits):
                mass*=q.numerator if b else q.denominator-q.numerator
            y+=mass
        y=Q(y,den)
    assert str(y)==key['response'],row

def main(prior,out):
    plan=json.loads((R/'PLAN.json').read_text())
    assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in plan['sha256'].items())
    train=[r for f in plan['replay_train'] for r in load(R/f)]
    old=json.loads((prior/'PLAN.json').read_text())
    seen={r['prompt'] for path in old['text_train']+['native/train.jsonl','native/dev.jsonl','dev/inputs.jsonl','challenge/inputs.jsonl'] for r in load(prior/path)}
    ids=set()
    def register(r):
        assert r['id'] not in ids and r['prompt'] not in seen
        ids.add(r['id'])
        seen.add(r['prompt'])
    for row in train:
        register(row)
        assert row['text']==row['prompt']+' '+row['response']
        env=bindings(row['prompt'])
        words=row['prompt'].split(' Evaluate ')[1].split('.')[0].split()
        if row['topic']=='op-order':
            assert len(row['labels'])==len(words)
            ops=[i for i in row['labels'] if i>=2]
            code=''.join('*+>'[i-2] for i in reversed(ops))+''.join(w for w in words if w in env)
            assert code==row['code'] and str(run(code,env,False))==row['response']
            continue
        if row['topic']=='op-syntax':
            assert len(row['labels'])==len(words)
            op=[i for i in row['labels'] if i>=2]
            assert len(op)==1
            symbol='*+>'[op[0]-2]
        else:
            vocab=[('product','multiplication','times','conjunction','intersection','AND'),
                   ('sum','total','plus','disjunction','union','OR'),
                   ('difference','subtraction','minus','implication','conditional','IMPLIES')]
            symbol=next('*+>'[i] for i,a in enumerate(vocab) if row['focus'] in a)
            assert row['focus'] in words
        code=symbol+''.join(k for k in words if k in env)
        assert str(run(code,env,row['prompt'].startswith('Boolean')))==row['response']
    for panel in ['mixed','long','cross','confirm']:
        groups=defaultdict(dict)
        inputs=load(R/(panel+'-inputs.jsonl'))
        keys=load(R/(panel+'-keys.jsonl'))
        assert len(inputs)==432
        for row,key in zip(inputs,keys,strict=True):
            assert set(row)=={'id','prompt'} and row['id']==key['id']
            register(row)
            check(row,key)
            groups[key['group']][key['variant']]=(row,key)
        assert len(groups)==108
        for g in groups.values():
            assert set(g)=={'prefix','mixed','tagged','swap'}
            assert len({g[v][1]['code'] for v in ('prefix','mixed','tagged')})==1
            a,b=g['tagged'],g['swap']
            assert a[1]['response']!=b[1]['response']
            assert Counter(a[0]['prompt'].replace('.','').split())==Counter(b[0]['prompt'].replace('.','').split())
    with out.open('w') as f:
        for row in train:
            print(json.dumps({k:row[k] for k in ('id','topic','group_id','language','prompt','response','text')}),file=f)
    assert hashlib.sha256(out.read_bytes()).hexdigest()==plan['replay_sha256']
    print(len(train),'train',len(ids)-len(train),'public controls',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
