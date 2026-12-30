"""Generate only from deterministic training seeds. No held source files are inputs."""
import json, random, gzip, hashlib
from pathlib import Path
from fractions import Fraction
from itertools import product
from math import gcd
R=Path(__file__).resolve().parent
def write(name,rows):
    p=R/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
def names(i):
    return ('Mira Nora Paul Rosa Ella Tom Zoe Ana Iris Nina Hugo Sara Adam Carl Bea Mila Leo Kai Otto Max Gina Omar Lily Joel Eve Ivan Tess Finn Mark Lex June Gail'.split()[i], 'Sue' if i<24 else 'Jill')
def typed(i,subject):
    def record(statements,question,formula,answer):
        text=' '.join(statements)+'\n'+question
        ends=[len(' '.join(statements[:j+1])) for j in range(len(statements))]
        return dict(id=f'gb-native-{subject}-{i}',subject=subject,formal='; '.join(formula),prompt=text+'\nAnswer:',
                    statement_ends=ends,question_end=len(text),answer=str(answer))
    if subject=='counts':
        a,b=['Mira','Nora'] if i%2 else ['Paul','Rosa']
        n,m,k,t,u=8+i%6,4+(i//2)%6+i//12,1+i%4,1+(i//3)%4,1+(i//5)%3
        target=a if i%4<2 else b
        return record([f'{a} has {n} pens.',f'{b} has {m} pens.',f'{a} finds {k}.',f'{a} gives {t} to {b}.',f'{b} loses {u}.'],
            f'How many pens does {target} have?',
            [f'c_start({a}, {n}, pens)',f'c_start({b}, {m}, pens)',f'c_find({a}, {k})',f'c_give({a}, {b}, {t})',f'c_lose({b}, {u})',f'q_count({target}, pens)'],
            n+k-t if target==a else m+t-u)
    if subject=='ahead':
        p,x,y=1+i%9,2+(i//9)%8,9-(i*5)%9
        return record([f'The lamp is on in {p} of 10 cases.',f'When the lamp is on, the fan is on in {x} of 10 cases.',
                       f'When the lamp is off, the fan is on in {y} of 10 cases.'],'How likely is the fan on?',
            [f'ch_base(the lamp, on, {p})',f'ch_rule(the lamp, on, the fan, on, {x})',f'ch_rule(the lamp, off, the fan, on, {y})','q_chance(the fan, on)'],
            f'{((p*x+(10-p)*y+5)//10)*10} percent')
    x,y,z=['kind','calm','brave'] if (i//2)%2 else ['quick','quiet','happy']
    a,b=names(i)
    q=[z,'shy',z][i%3]
    who=b if i%3==2 else a
    return record([f'{a} is {x}.',f'{b} is not {y}.',f'All {x} people are {y}.',f'No {y} person is shy.',f'{x.capitalize()} and {y} people are {z}.'],
      f'Is {who} {q}?',[f'r_fact({a}, {x})',f'r_not({b}, {y})',f'r_if({x}, {y})',f'r_ifnot({y}, shy)',f'r_and({x}, {y}, {z})',f'q_logic({who}, {q})'],
      ('false' if q=='shy' else 'true') if who==a else ('false' if q==y else 'unknown'))
def bank():
    for split,ids in [('train',range(24)),('dev',range(24,32))]:
        rows=[typed(i,s) for i in ids for s in ('counts','logic','ahead')]
        write('native/'+split+'.jsonl',rows)
def prepare(out):
    for s in ['train','dev']:
        p=Path(out)/'bank'
        p.mkdir(parents=True,exist_ok=True)
        (p/(s+'.jsonl.gz')).write_bytes(gzip.compress((R/'native'/(s+'.jsonl')).read_bytes(),mtime=0))
def qa(key,family,prompt,y,**meta):
    prompt+='\nAnswer:'
    y=str(y)
    return dict(id=key,group_id=key,topic=family,language='en',prompt=prompt,response=y,
                text=prompt+' '+y,**meta)
# Shared binary constructors. Events are distinct and independent, so
# each subtree is independent of its sibling.
lex={
    'arithmetic':(('product','multiplication'),('sum','total')),
    'logic':(('conjunction','intersection'),('disjunction','union')),
    'probability':(('intersection','conjunction'),('union','disjunction'))}
def phrase(domain,seed,n,alias,split,noise=False):
    r=random.Random(seed)
    names=r.sample('ABCDEFGHIJKL' if split=='train' else 'MNOPQRSTUVWX',n)
    values={k:Fraction(r.randrange(1,5)) if domain=='arithmetic' else
            Fraction(r.randrange(2)) if domain=='logic' else Fraction(r.randrange(1,5),5) for k in names}
    def tree(keys,depth):
        if len(keys)==1:
            k=keys[0]
            suffix=['marked' if split=='challenge' else 'labelled',lex[domain][(ord(k)+seed)%2][alias]] if noise else []
            return [k]+suffix,[1]+[0]*len(suffix),k,values[k]
        cut=r.randrange(1,len(keys))
        op=r.randrange(2) if split=='challenge' else (depth+seed)%2
        a,x,u,s=tree(keys[:cut],depth+1)
        b,z,v,t=tree(keys[cut:],depth+1)
        y=s*t if not op else (s+t if domain=='arithmetic' else 1-(1-s)*(1-t))
        return (['the',lex[domain][op][alias],('for' if split=='challenge' and alias else 'of')]+a+['and']+b,
                [0,op+2,0]+x+[0]+z,('*+'[op]+u+v),y)
    words,tags,code,y=tree(names,0)
    expr=' '.join(words)
    intro={'logic':'Boolean values use 0 for false and 1 for true. Union means inclusive OR and intersection means AND.',
           'arithmetic':'Use integer arithmetic.',
           'probability':'All events are mutually independent. Union is inclusive. Give a reduced fraction or integer.'}[domain]
    pairs=', '.join(f'{k}={values[k]}' for k in sorted(values))
    text=f'{intro} {pairs}.'
    if noise:text+=' Labels are annotations only.'
    text+=(' Find the probability of ' if domain=='probability' else ' Evaluate ')+expr+'.'
    return qa(f'gb-{split}-{domain}-{seed}-{alias}-{int(noise)}','recursive-'+domain,text,y,
              expr=expr,labels=tags,code=code,domain=domain,n=n,alias=alias,noise=noise,
              bindings={k:[v.numerator,v.denominator] for k,v in values.items()})
def recursion():
    table={w:i for group in lex.values() for i,tokens in enumerate(group) for w in tokens}
    (R/'lessons'/'aliases').write_text(''.join(f'{k} {v}\n' for k,v in table.items()))
    for domain in lex:
        rows=[phrase(domain,(60600+i if i in (34,24) else 50319+i)+100*j,2+i%2,0,'train',bool(j)) for j in range(2) for i in range(40)]
        write('recursive/'+domain+'.jsonl',rows)
    panel('dev',[3,5,9],90750)
    panel('challenge',[4,8,11],150400)
def panel(split,lengths,start):
    inputs=[];answers=[]
    for domain,n,i,alias,noise in product(lex,lengths,range(12),range(2),[False,True]):
        row=phrase(domain,start+100*n+i,n,alias,split,noise)
        inputs.append({k:row[k] for k in ('id','prompt','domain','expr','bindings')})
        answers.append({k:row[k] for k in ('id','domain','n','alias','noise','code','response')})
    write(split+'/inputs.jsonl',inputs)
    write(split+'/keys.jsonl',answers)
if __name__=='__main__':
    bank();recursion();prepare('work')
