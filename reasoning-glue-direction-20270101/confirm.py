"""New names and held recombinations for a separate six-rule panel."""
import json
import random
from pathlib import Path
from generate import group, RULE

if __name__=='__main__':
    used=set()
    for file in ['train','dev','long']:
        for line in Path(file+'.jsonl').read_text().splitlines():
            import re
            used.update(re.findall('[a-z]{7}',json.loads(line)['formal']))
    RULE['en'][4:] = ['If someone has {a} then {b} follows','{b} holds when {a} holds']
    RULE['uk'][4:] = ['Якщо хтось має {a} то {b} випливає','{b} діє коли {a} діє']
    rng=random.Random('independent-six-13219')
    with Path('confirm.jsonl').open('w', encoding='utf8') as out:
        for i in range(128):
            for r in group(rng, ('en','uk')[i%2], 6, 'confirm'+str(i), True, used):
                print(json.dumps(r,ensure_ascii=False,sort_keys=True),file=out)
