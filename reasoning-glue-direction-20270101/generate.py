"""Synthetic bilingual implication parsing. Four aligned records per world."""
import json
import random
import string
from pathlib import Path

RULE = {
    'en': ['If {a} then {b}', '{b} follows from {a}', 'Having {a} implies {b}',
           '{b} holds if {a} holds', 'If {a} holds then {b} holds', '{b} follows if someone has {a}'],
    'uk': ['Якщо {a} то {b}', '{b} випливає з {a}', 'Наявність {a} означає {b}',
           '{b} діє якщо {a} діє', 'Якщо {a} діє то {b} діє', '{b} випливає якщо хтось має {a}'],
}


def group(rng, lang, n, idx, novel, used):
    def name():
        while True:
            x = ''.join(rng.choices(string.ascii_lowercase, k=7))
            if x not in used:
                used.add(x)
                return x
    traits = [name() for _ in range(n+1)]
    person, other = name(), name()
    k = rng.randrange(n)
    order = list(range(n+2))
    rng.shuffle(order)
    focus = order.index(k)
    styles = [rng.randrange(4) for _ in range(n)]
    if novel:
        styles = [rng.randrange(4,6) if i%2 else s for i,s in enumerate(styles)]
    first = rng.randrange(2)
    layouts = [2*rng.randrange(2)+first, 2*rng.randrange(2)+1-first]
    if novel:
        layouts[1] = 4+1-first
    for reverse in (0,1):
        for view in (0,1):
            statements, text, ends = [], '', []
            for i in order:
                if i < n:
                    a,b = traits[i:i+2]
                    if i==k and reverse:
                        a,b = b,a
                    template = RULE[lang][layouts[view] if i==k else styles[i]]
                    phrase = template.format(a=a,b=b)
                    statements.append(f'r_if({a}, {b})')
                else:
                    a,b = (person,traits[0]) if i==n else (other,traits[-1])
                    phrase = f'{a} has {b}' if lang=='en' else f'{a} має {b}'
                    statements.append(f'r_fact({a}, {b})')
                text += (' ' if text else '')+phrase+' .'
                ends.append(len(text.encode()))
            goal = traits[-1]
            text += f' Does {person} have {goal} ?' if lang=='en' else f' Чи має {person} {goal} ?'
            question = f'q_logic({person}, {goal})'
            yield dict(world=idx, language=lang, focus=focus, reverse=reverse, view=view,
                       prompt=text, statement_ends=ends, formal='; '.join(statements+[question]),
                       entailed=not reverse)


def build():
    used = set()
    for split, count, n, novel in [('train',256,4,False),('dev',128,4,False),('long',128,8,True)]:
        rng = random.Random('role-pairs-v1-'+split)
        with Path(split+'.jsonl').open('w', encoding='utf8') as out:
            for i in range(count):
                for r in group(rng, ('en','uk')[i%2], n, split+str(i), novel, used):
                    print(json.dumps(r,ensure_ascii=False,sort_keys=True),file=out)


if __name__ == '__main__':
    build()
