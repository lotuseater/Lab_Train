"""Audit both UTF-8 banks, unseen compositions and Native engine labels."""
from collections import Counter
import gzip,json,os,subprocess,re

seen=set()
ids=set()
clauses=set()
for split in ['train','held']:
    rows=list(map(json.loads,gzip.open(split+'.jsonl.gz')))
    assert len(rows)==(896 if split=='train' else 256)
    programs=[]
    counts=Counter()
    for r in rows:
        assert r['split']==split and r['id'] not in ids and r['prompt'] not in seen
        seen.add(r['prompt'])
        ids.add(r['id'])
        raw=r['prompt'].encode()
        bounds=[0]+r['statement_ends']+[r['question_end']]
        spans=[raw[i:j].decode().strip() for i,j in zip(bounds,bounds[1:])]
        assert len(spans)==5 and spans[-1].endswith('?')
        for span,(_,fields) in zip(spans,r['statements']+[r['question']],strict=True):
            assert sorted(re.findall(r'\b[a-z]\b',span))==sorted(fields.values())
        text=spans[r['focus']]
        key=re.sub(r'\b[a-z]\b','*',text)
        if split=='held':
            assert key not in clauses
        else:
            clauses.add(key)
        # Independent count on the controlled language only. "неправда" is
        # one negative operator. "відсутня" and "absent" negate the atom.
        negatives=len(re.findall(r'\b(?:неправда|хибно|false|not|відсутня|absent)\b',text))
        assert r['statements'][r['focus']][0]==('r_ifnot' if negatives%2 else 'r_if')
        seq='; '.join(f"{op}({', '.join(args.values())})" for op,args in r['statements']+[r['question']])
        assert r['formal']==seq+' => '+r['answer']+'.'
        programs.append(seq)
        counts[r['language'],r['answer']]+=1
    pred=subprocess.check_output([os.environ['SOLVE']],input='\n'.join(programs)+'\n',text=True)
    assert pred.splitlines()==[r['answer'] for r in rows]
    print(split,counts)
