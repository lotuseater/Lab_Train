# Independent check of reasoning-glue-bridge-20261230-induction evaluation keys: values from the prompt's bindings,
# the tree from the key's code, and for prefix-worded prompts also the tree read from the English itself.
import json,re,sys,collections
REVERSE='--reverse' in sys.argv  # negative control: difference second minus first, implication b->a; must fail
sys.argv=[a for a in sys.argv if a!='--reverse']
from fractions import Fraction as F
OPS={'product':'*','sum':'+','difference':'>','conjunction':'*','disjunction':'+','implication':'>','intersection':'*','union':'+'}
def read_english(s):
    w=s.replace('.',' ').split(); i=0
    def ex():
        nonlocal i
        if w[i]=='the':
            op=OPS[w[i+1]]; assert w[i+2]=='of'; i+=3; a=ex(); assert w[i]=='and',(w[i:i+5]); i+=1; b=ex(); return op+a+b
        v=w[i]; i+=1; assert re.fullmatch('[A-Z]',v),v; return v
    t=ex(); assert i==len(w),w[i:]; return t
def ev(code,val,dom):
    i=0
    def e():
        nonlocal i
        c=code[i]; i+=1
        if c.isalpha(): return val[c]
        a=e(); b=e()
        if dom=='arithmetic': return {'*':a*b,'+':a+b,'>':(b-a) if REVERSE else a-b}[c]
        if dom=='logic': return {'*':a&b,'+':a|b,'>':int((not b) or a) if REVERSE else int((not a) or b)}[c]
        return {'*':a*b,'+':1-(1-a)*(1-b),'>':(1-b*(1-a)) if REVERSE else 1-a*(1-b)}[c]
    r=e(); assert i==len(code); return r
def fmt(x,dom): return str(x.numerator) if dom=='probability' and x.denominator==1 else (f"{x.numerator}/{x.denominator}" if dom=='probability' else str(x))
c=collections.Counter()
import os
for p in sys.argv[1:]:
    I={json.loads(l)['id']:json.loads(l)['prompt'] for l in open(p+'-inputs.jsonl')}
    byg=collections.defaultdict(dict)
    for l in open(p+'-keys.jsonl'):
        k=json.loads(l); s=I[k['id']]; d=k['domain']
        val={a:(F(b) if d=='probability' else int(b)) for a,b in re.findall(r'\b([A-Z])=(\d+(?:/\d+)?)',s)}
        letters=set(re.findall('[A-Z]',k['code']))
        c['each binding used once' if sorted(re.findall('[A-Z]',k['code']))==sorted(val) else 'BINDINGS DIFFER']+=1
        r=fmt(ev(k['code'],val,d),d); c[('agree',r==k['response'])]+=1
        if r!=k['response']: print('DIFF',k['id'],r,k['response'])
        if k['variant']=='prefix':
            m=re.search(r'(?:Evaluate|Find the probability of) (the .*?)\.?\nAnswer:',s)
            t=read_english(m.group(1)); c[('english tree = code',t==k['code'])]+=1
        byg[k['group']][k['variant']]=(k['code'],k['response'])
    for g,v in byg.items():
        c[('prefix/mixed/tagged share code and answer',len({v[x] for x in('prefix','mixed','tagged')})==1)]+=1
        c[('swap changes answer',v['swap'][1]!=v['prefix'][1])]+=1
        c[('swap keeps letters',sorted(v['swap'][0])==sorted(v['prefix'][0]))]+=1
print(dict(c))
