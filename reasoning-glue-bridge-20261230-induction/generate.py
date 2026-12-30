"""Shallow demonstrations and paired public controls. Standard library only."""
import json
from fractions import Fraction as Q
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent
WORDS = (
    (('product','multiplication','times'),('sum','total','plus'),('difference','subtraction','minus')),
    (('conjunction','intersection','AND'),('disjunction','union','OR'),('implication','conditional','IMPLIES')))
DOMAINS = ['arithmetic','logic','probability']
INTRO = ['Use integer arithmetic. Difference and subtraction use first minus second.',
         'Boolean values use 0 for false and 1 for true. Use material implication and inclusive OR.',
         'All events are mutually independent. Use material implication and inclusive union. Give a reduced fraction or integer.']

def write(name,rows):
    (ROOT/name).write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))

def operation(domain,i,a,b):
    if domain==0:
        return (a*b,a+b,a-b)[i]
    return (a*b,1-(1-a)*(1-b),1-a*(1-b))[i]

def problem(d,env,expr,noise=False):
    pairs=', '.join(f'{k}={env[k]}' for k in sorted(env))
    note=' Labels are annotations only.' if noise else ''
    question=' Find the probability of ' if d==2 else ' Evaluate '
    return f'{INTRO[d]} {pairs}.{note}{question}{expr}.\nAnswer:'

def training(key,topic,prompt,y,group=None,**kw):
    return dict(id=key,topic=topic,prompt=prompt,response=str(y),language='en',
                group_id=group or key,text=prompt+' '+str(y),**kw)

def demonstrations():
    rows=[]
    for d,pairs in enumerate([[(2,2),(1,2),(3,1),(4,2)],[(0,0),(1,1),(1,0),(0,1)]]):
        for i,aliases in enumerate(WORDS[d]):
            for j,word in enumerate(aliases):
                for t,(a,b) in enumerate(pairs):
                    if j==2:
                        phrase=f'( A {word} B )'
                    else:
                        phrase=f'the {word} of A and B'
                    prompt=problem(d,dict(A=a,B=b),phrase)
                    rows.append(training(f'op-demo-{len(rows)}','op-demo',prompt,
                                         operation(d,i,a,b),f'demo-{word}',focus=word,step=t))
    return rows

def tree(r,keys,root=False):
    if len(keys)==1:
        return keys[0]
    cut=r.randrange(1,len(keys))
    return (2 if root else r.randrange(3),tree(r,keys[:cut]),tree(r,keys[cut:]))

def evaluate(node,d,env):
    if isinstance(node,str):
        return node,env[node]
    i,a,b=node
    ca,x=evaluate(a,d,env)
    cb,y=evaluate(b,d,env)
    return '*+>'[i]+ca+cb,operation(d,i,x,y)

def render(node,d,r,mixed,notes,style,swap=False):
    # (surface, label) pairs only train the shallow arithmetic tagger.
    # Choose node forms before inserting annotations so paired views align.
    vocabulary=WORDS[int(d!=0)]
    def rec(node,root=False):
        if isinstance(node,str):
            return [(node,1)]
        i,a,b=node
        j=(r.randrange(1 if root else 0,3) if mixed else 0)
        left,right=rec(a),rec(b)
        if root and swap:
            left,right=right,left
        w=(vocabulary[i][j],2+i)
        if j==2:
            return [('(',0)]+left+[w]+right+[(')',0)]
        return [('the',0),w,('of' if j==0 else 'for',0)]+left+[('and',0)]+right
    tokens=rec(node,True)
    annotations={k:(r.choice(r.choice(vocabulary)),r.choice(style)) for k,t in sorted(tokens) if t==1}
    # Assign by variable so a swap keeps all annotations fixed.
    out=[]
    for word,tag in tokens:
        out.append((word,tag))
        if notes and tag==1:
            name,mark=annotations[word]
            if mark in ('before','front'):
                out.pop()
                phrase='the variable tagged '+name+' named' if mark=='before' else 'a variable bearing mark '+name+' called'
                out.extend((v,0) for v in phrase.split())
                out.append((word,tag))
            else:
                out.extend((v,0) for v in (mark+' '+name).split())
    return ' '.join(w for w,t in out),[t for w,t in out]

def grammar():
    rows=[]
    r=Random(48172)
    while len(rows)<64:
        n=len(rows)
        a,b=r.sample('ABCDEFGHIJKL',2)
        i=n%3
        env={a:r.randrange(1,6),b:r.randrange(1,6)}
        w=WORDS[0][i][2]
        decoy=r.choice(WORDS[0])[2]
        tokens=[('(',0),(a,1)]
        if n%2:
            tokens+=[('labelled',0),(decoy,0)]
        tokens.extend([(w,i+2),(b,1),(')',0)])
        p=problem(0,env,' '.join(k for k,v in tokens),bool(n%2))
        if all(p!=x['prompt'] for x in rows):
            rows.append(training(f'op-syntax-{n}','op-syntax',p,operation(0,i,env[a],env[b]),
                                 labels=[v for k,v in tokens]))
    return rows

def matched(front):
    r=Random(12987)
    rows=[]
    for i in range(32):
        a,b,c=r.sample('ABCDEFGHIJKL',3)
        env={k:r.randint(1,5) for k in (a,b,c)}
        outer,inner=i%3,(i//3)%3
        mark=r.choice(WORDS[0])[2]
        words=[('(',0),('(',0),(a,1),(WORDS[0][inner][2],inner+2),(b,1),(')',0),
               (WORDS[0][outer][2],outer+2)]
        if front:
            words.extend([('a',0),('variable',0),('labelled',0),(mark,0),('called',0),(c,1)])
        else:
            words.extend([(c,1),('with',0),('a',0),('label',0),('saying',0),(mark,0)])
        words.append((')',0))
        prompt=problem(0,env,' '.join(k for k,v in words),True)
        code,y=evaluate((outer,(inner,a,b),c),0,env)
        rows.append(training(f'op-order-{int(front)}-{i}','op-order',prompt,y,
                             f'op-order-{i}',labels=[v for k,v in words],code=code))
    return rows

def panel(name,lengths,styles,seed):
    prompts,keys=[],[]
    for d in range(3):
        for n in lengths:
            for i in range(12):
                # Ensure every root reversal changes the correct result.
                r=Random(seed+10000*d+100*n+i)
                while True:
                    symbols=r.sample('MNOPQRSTUVWX',n)
                    env={k:[r.randint(1,4),r.randrange(2),Q(r.randrange(1,5),5)][d] for k in symbols}
                    node=tree(r,symbols,True)
                    rev=(2,node[2],node[1])
                    if evaluate(node,d,env)[1]!=evaluate(rev,d,env)[1]:
                        break
                group=f'{name}-{d}-{n}-{i}'
                variant_seed=r.getrandbits(48)
                for variant in ['prefix','mixed','tagged','swap']:
                    mixed=variant!='prefix'
                    notes=variant in ('tagged','swap')
                    expr,_=render(node,d,Random(variant_seed),mixed,notes,styles,swap=variant=='swap')
                    code,y=evaluate(rev if variant=='swap' else node,d,env)
                    uid=group+'-'+variant
                    prompts.append(dict(id=uid,prompt=problem(d,env,expr,notes)))
                    keys.append(dict(id=uid,group=group,domain=DOMAINS[d],n=n,variant=variant,code=code,response=str(y)))
    write(name+'-inputs.jsonl',prompts)
    write(name+'-keys.jsonl',keys)

if __name__=='__main__':
    write('examples.jsonl',demonstrations())
    write('syntax.jsonl',grammar())
    panel('mixed',[3,5,8],['marked','tagged'],3615200)
    panel('long',[7,10,12],['bearing the label','with tag','marked'],5417800)
    panel('cross',[4,6,11],['before','tagged as'],8619270)
    write('pre.jsonl',matched(True))
    write('post.jsonl',matched(False))
    panel('confirm',[5,9,12],['front','carrying mark'],9200149)
