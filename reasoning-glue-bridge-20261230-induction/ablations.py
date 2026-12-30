"""Train-only projections to isolate nested structure and extra examples."""
import json
from pathlib import Path

root=Path(__file__).resolve().parent
def make():
    for name in ('nested','flat'):
        with (root/(name+'.jsonl')).open('w') as out:
            for i,line in enumerate((root/'post.jsonl').read_text().splitlines()):
                r=json.loads(line)
                intro,q=r['prompt'].split(' Labels are annotations only. Evaluate ')
                w=q.split('.')[0].split()
                tags=r['labels']
                assert w[8:12]==['with','a','label','saying'] and len(w)==len(tags)==14
                words=w[:8]+w[-1:]
                labels=tags[:8]+tags[-1:]
                if name=='flat':
                    # Two separate shallow expressions with the same operator
                    # occurrences, without a nested operand. Train on roles only.
                    for j,(selection,roles) in enumerate([(words[1:6],labels[1:6]),
                        (['(',w[2],w[6],w[7],')'],[0,1,tags[6],1,0])]):
                        header,pairs=intro[:-1].rsplit('. ',1)
                        env=', '.join(pair for pair in pairs.split(', ') if pair[0] in selection)
                        prompt=header+'. '+env+'. Evaluate '+' '.join(selection)+'.\nAnswer:'
                        print(json.dumps(dict(id=f'control-{name}-{i}-{j}',prompt=prompt,labels=roles)),file=out)
                    continue
                prompt=intro+' Evaluate '+' '.join(words)+'.\nAnswer:'
                print(json.dumps(dict(id=f'control-{name}-{i}',prompt=prompt,labels=labels)),file=out)
if __name__=='__main__':
    make()
