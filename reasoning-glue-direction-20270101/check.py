"""Independent structural and entailment checks on the paired reader fixtures."""
import json
from pathlib import Path
import re


def check():
    vocab = set()
    for a,b in zip(Path('train.jsonl').read_text().splitlines(),
                   Path('varied.jsonl').read_text().splitlines(),strict=True):
        x,y=json.loads(a),json.loads(b)
        for k in ['prompt','statement_ends']:
            del x[k],y[k]
        assert x==y
    for split,n,count in [('train',4,256),('dev',4,128),('long',8,128),('confirm',6,128),('varied',4,256)]:
        if split=='varied':
            vocab.clear()
        rows = [json.loads(line) for line in Path(split+'.jsonl').read_text().splitlines()]
        assert len(rows)==4*count
        for q in range(0,len(rows),4):
            group = rows[q:q+4]
            base = group[0]
            f = base['focus']
            assert [(r['reverse'],r['view']) for r in group]==[(0,0),(0,1),(1,0),(1,1)]
            assert len({r['world'] for r in group})==1
            identifier = set(re.findall('[a-z]{7}',base['formal']))
            assert len(identifier)==n+3 and identifier.isdisjoint(vocab)
            vocab.update(identifier)
            payloads = []
            for r in group:
                raw = r['prompt'].encode()
                ends = [0]+r['statement_ends']+[len(raw)]
                spans = [raw[a:b].decode() for a,b in zip(ends,ends[1:])]
                fields = re.findall(r'(r_fact|r_if|q_logic)\(([a-z]+), ([a-z]+)\)',r['formal'])
                assert len(spans)==len(fields)==n+3 and fields[f][0]=='r_if'
                for text,(_,a,b) in zip(spans,fields):
                    tokens = text.split()
                    assert a in tokens and b in tokens
                    if _ == 'r_if':
                        # A leading trait followed by follows/holds is consequent-first.
                        if tokens[0] in ('If','Якщо','Having','Наявність','When','Коли'):
                            assert tokens.index(a)<tokens.index(b)
                        else:
                            assert tokens[0]==b and tokens.index(a)>0
                    elif _=='r_fact':
                        assert tokens[0]==a and tokens[2]==b
                assert fields[-1][0]=='q_logic'
                _,person,goal=fields[-1]
                closure={b for t,a,b in fields if t=='r_fact' and a==person}
                for _ in range(n):
                    closure.update(b for t,a,b in fields if t=='r_if' and a in closure)
                assert (goal in closure)==r['entailed']==(not r['reverse'])
                assert r['focus']==f
                payloads.append((spans,fields))
            spans,fields=payloads[0]
            for i,(s,t) in enumerate(payloads):
                assert s[:f]+s[f+1:]==spans[:f]+spans[f+1:]
                assert t[:f]+t[f+1:]==fields[:f]+fields[f+1:]
                assert t[f][1:]==(fields[f][1:] if i<2 else fields[f][1:][::-1])
            assert len({s[f] for s,t in payloads})==4
        print(split,count,'worlds checked')


if __name__=='__main__':
    check()
