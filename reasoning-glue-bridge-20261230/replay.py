"""Training counterparts for session tasks. Never read the old development prompts here."""
from build import *
def examples():
    rng=random.Random(937711)
    rows=[]
    def add(fam,i,p,y,**meta):
        rows.append(qa(f'gb-{fam}-{i}',fam,p,y,**meta))
    for i in range(24):
        a,b=rng.sample(['Sonia','Eric','Ivan','Pia','Mila','Vera','Adam','Jay'],2)
        u,v=rng.sample(['puzzles','books','kites','cups','oranges','dolls'],2)
        # Four matched questions and interleaved changes. All subtractions are feasible.
        names=[a,b];items=[u,v]
        ledger={(p,k):rng.randrange(8,19) for p,k in product(names,items)}
        lines=[]
        for name in names:
            lines.append(f'{name} has {ledger[name,u]} {u} and {ledger[name,v]} {v}.')
        for j in range([2,5,8,12][i%4]):
            name=rng.choice(names);k=rng.choice(items)
            d=rng.choice([-1,1])*rng.randint(1,4)
            if ledger[name,k]+d<0:d=-d
            ledger[name,k]+=d
            lines.append(f"{name} {rng.choice(['','now ','also ','now also '])}{'adds' if d>0 else 'loses'} {abs(d)} {k}.")
        for j,(name,k) in enumerate(product(names,items)):
            add('ledger',4*i+j,' '.join(lines)+f' How many {k} does {name} have now? Give digits only.',ledger[name,k],
                group=f'ledger-{i}',ledger=[[p,w,c] for (p,w),c in ledger.items()],query=[name,k])
        # Endpoint inversion, distractor order, coordinated descriptions and competing polarity.
        x,y=rng.randint(4,35),rng.randint(4,35)
        base=rng.randint(70,100)
        one=f'{x} more {u} (with fewer stars and stripes)' if i%2 else f'more red and white {u} by {x}'
        two=f'fewer {v} by {y}' if i%2 else f'{y} fewer {v}'
        fact=f"Compared with {b}, {a} has {one} {['and','but','yet'][i%3]} {two}."
        for j,(k,delta) in enumerate([(u,x),(v,-y)]):
            for reverse in range(2):
                src,dst,known,wanted=(a,b,base+delta,base) if reverse else (b,a,base,base+delta)
                add('comparison',4*i+2*j+reverse,f'{fact} {src} has {known} {k}. How many {k} does {dst} have? Give digits only.',
                    wanted,group=f'comparison-{i}',roles=[a,b,k,delta,src,known])
        # Paired carries and ambiguous leading digits.
        width=[1,2,3,5,9,16,32,4][i%8]
        x=10**width-rng.randint(1,5)
        for j,delta in enumerate([1,9]):
            add('carry',2*i+j,f'{a} has {x} {u}. {a} gets {delta} more. How many {u} now? Give all digits.',x+delta,
                group=f'carry-{i}',operands=[str(x),str(delta)])
        # Concrete and symbolic answers for the same facts.
        x,y,z=rng.sample(range(19,58),3)
        add('inverse',i,f'Gross = Cost + Tax. Due = Gross - Credit. Tax is {x}, Credit is {y}, Due is {z}. Find Cost in digits.',z+y-x,operands=[x,y,z])
        name=rng.choice(['Sales','Hours','Length','Volume'])
        add('formula',i,f'{name} = Base + Extra{i}. Net = {name} - Loss. Solve for Base using only Net, Loss and Extra{i}, in that order. Write the right side.', f'Net + Loss - Extra{i}')
        op=['AND','OR','XOR','IMPLIES','EQUIVALENT'][i%5]
        bval=(i//5)%2;cval=(i//10)%2
        possible=[p for p in [0,1] if {'AND':p&bval,'OR':p|bval,'XOR':p^bval,'IMPLIES':(not p or bval),'EQUIVALENT':p==bval}[op]==cval]
        add('truth',i,f'For bits A{i}, B and C, A{i} {op} B = C. B={bval}, C={cval}. Give A{i} as 0, 1, either or impossible.',
            'impossible' if not possible else 'either' if len(possible)==2 else possible[0],relation=[op,bval,cval])
        # Rare rows, missing evidence and joint versus conditional mass.
        large=200+i*17
        pos,neg=(0,0) if i%4==0 else (i+1,1+i%5)
        den=pos+neg
        for j in range(2):
            query=['a rare row and positive','positive given a rare row'][j]
            add('conditional',2*i+j,f'Counts are common positive {large}, common negative 100, rare positive {pos}, rare negative {neg}. Probability of {query}? Give a reduced fraction, integer or unknown for zero evidence.',
               'unknown' if j and not den else Fraction(pos,den if j else den+large+100),group=f'conditional-{i}',table=[large,100,pos,neg],conditional=j)
    for row in rows:
        if 'group' in row:row['group_id']=row.pop('group')
    return rows

def make():
    rows=examples()
    write('reasoning/train.jsonl',rows)
    for d in lex:
        rows+=list(map(json.loads,(R/'recursive'/(d+'.jsonl')).read_text().splitlines()))
    return rows
if __name__=='__main__':make()

def linguistic():
    found={}
    for source in ['scope','scope_plus','governors','train','mixed']:
        for line in (R/'lessons'/source).read_text().splitlines():
            noun,*fields=line.split()
            if source in ['scope','scope_plus']:
                tags,*words=fields
                target=' '.join(['clauses','adjectives','nouns','verbs'][int(t)] for t in tags if t!='-')
                task='Classify each and in order as clauses (between comparisons), adjectives, nouns or verbs.'
            elif source=='governors':
                _,tags,*words=fields
                target=' '.join(w for w,t in zip(words,tags,strict=True) if t=='1')
                task='List the two main quantity comparison words in order, ignoring modifiers.'
            else:
                front,side,negative,*words=fields
                target=['more','fewer'][int(negative)]
                task=f'Does the owner have more or fewer {noun} than the reference person?'
            p=' '.join(words)+'. '+task
            if p in found and found[p]!=target:raise ValueError(p)
            found[p]=target
    for line in (R/"lessons/grammar").read_text().splitlines():
        _,tags,links,*words=line.split()
        labels=["other","noun","adjective","verb","connector","increase","decrease","person","quantity"]
        assert len(tags)==len(links)==len(words)
        p=" ".join(words)+". Tag each token with one of "+", ".join(labels)+". Give the tags in order."
        found[p]=" ".join(labels[int(t)] for t in tags)
    write('reasoning/language.jsonl',[qa(f'gb-language-{i}','language',p,t) for i,(p,t) in enumerate(found.items())])
if __name__=='__main__':
    linguistic()
    from prepare import digest
    plan=dict(native_train='native/train.jsonl',native_dev='native/dev.jsonl',
       stages={'A':'native_train','B2':'native_train','C':['native_train','text_train'],'story':'lessons','recursive_reader':'recursive/arithmetic.jsonl'},
       text_train=['reasoning/train.jsonl','reasoning/language.jsonl']+['recursive/'+d+'.jsonl' for d in lex],
       evaluation_only=['native/dev.jsonl','dev','challenge'],sha256=digest())
    (R/'PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
