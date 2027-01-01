"""Re-render half the training worlds, keeping all names, statements and labels."""
import json
from pathlib import Path
import re

EXTRA = {
    'en': ['If someone has {a} then {b} holds', '{b} follows when {a} holds',
           'When {a} holds then {b} follows', '{b} holds for someone with {a}'],
    'uk': ['Якщо хтось має {a} то {b} діє', '{b} випливає коли {a} діє',
           'Коли {a} діє то {b} випливає', '{b} діє для особи з {a}'],
}


def vary(row, index):
    if index%4 < 2:
        return row
    raw = row['prompt'].encode()
    ends = [0]+row['statement_ends']
    out = b''
    positions = []
    args = re.findall(r'(r_fact|r_if)\(([a-z]+), ([a-z]+)\)',row['formal'])
    for i,(kind,a,b) in enumerate(args):
        original = raw[ends[i]:ends[i+1]]
        if kind=='r_if':
            text = original.decode()
            order = int(text.split().index(b)<text.split().index(a))
            template = EXTRA[row['language']][2*((index//4+i)%2)+order]
            original = ((' ' if i else '')+template.format(a=a,b=b)+' .').encode()
        out += original
        positions.append(len(out))
    row['prompt']=(out+raw[ends[-1]:]).decode()
    row['statement_ends']=positions
    return row


if __name__ == '__main__':
    with Path('varied.jsonl').open('w', encoding='utf8') as out:
        for i,line in enumerate(Path('train.jsonl').read_text().splitlines()):
            print(json.dumps(vary(json.loads(line),i//4),ensure_ascii=False,sort_keys=True),file=out)
