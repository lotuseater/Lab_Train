"""Train or unseen contrast by explicit split."""
import gzip
import json
import random
from pathlib import Path
import sys

dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True)
split=sys.argv[2]
assert split in ('train','unseen')
train=split=='train'
rng = random.Random(13721 if train else 27131)
def labels(prefix,n):
    return [prefix+a+b+c for a in 'aeiou' for b in 'klmn' for c in 'aeiou'][:n]
names=labels('B' if train else 'J',24)
traits=labels('v' if train else 'z',30)
rng.shuffle(names)
rng.shuffle(traits)
rows = []
for i in range(12):
    subject, other = names[2*i:2*i+2]
    pair = traits[2*i:2*i+2]
    bodies = rng.sample(traits[24:], 2)
    signs = [('true','false'), ('true','unknown'), ('false','unknown')][i%3]
    if (i//3)%2:
        signs = signs[::-1]
    order = rng.sample(range(4),4)
    group = f'{split}13721-{i}'
    for lang in ('en','uk'):
        uk = lang == 'uk'
        parts = []
        for j,(t,x,status) in enumerate(zip(pair,bodies,signs,strict=True)):
            person = other if status == 'unknown' else subject
            fact = f'У {person} є позначка {x}.' if uk else f'{person} has the {x} badge.'
            neg = status == 'false' or (status == 'unknown' and i//3 >= 2)
            if uk:
                verb = 'не має позначки' if neg else 'має позначку'
                rule = f'Хто має позначку {x}, той {verb} {t}.'
            else:
                verb = 'does not have' if neg else 'has'
                rule = f'Anyone with the {x} badge {verb} the {t} badge.'
            parts.extend([('r_fact',dict(who=person,trait=x),fact),
                          ('r_ifnot' if neg else 'r_if',dict(trait=x,trait2=t),rule)])
        statements, ends, text = [], [], ''
        for k in order:
            op, fields, sentence = parts[k]
            text += (' ' if text else '') + sentence
            ends.append(len(text.encode()))
            statements.append([op,fields])
        formal = '; '.join(op+'('+', '.join(f.values())+')' for op,f in statements)
        for j,t in enumerate(pair):
            d = pair[1-j]
            queries = {
                'plain': f'Чи є у {subject} позначка {t}?' if uk else f'Does {subject} have the {t} badge?',
                'first': f'Якщо відкласти {d}, чи є у {subject} позначка {t}?' if uk else f'Setting {d} aside, does {subject} have the {t} badge?',
                'last': f'Чи є у {subject} позначка {t}, якщо відкласти {d}?' if uk else f'Does {subject} have the {t} badge, setting {d} aside?',
                'early': f'Не беручи до уваги {d}, чи має {subject} позначку {t}?' if uk else f'Ignoring {d}, is the {t} badge held by {subject}?',
                'late': f'Чи має {subject} позначку {t}, не беручи до уваги {d}?' if uk else f'Is the {t} badge held by {subject}, ignoring {d}?',
            }
            if train:
                focus = f'чи має {subject} позначку {t}' if uk else f'does {subject} have the {t} badge'
                other_clause = f'пропустивши позначку {d}' if uk else f'skipping the {d} badge'
                queries = dict(plain=focus+'?', first=other_clause+', '+focus+'?', last=focus+', '+other_clause+'?',
                    early=(f'Попри {d}, чи є у {subject} позначка {t}?' if uk else f'Despite {d}, does the {t} badge belong to {subject}?'),
                    late=(f'Чи є у {subject} позначка {t}, попри {d}?' if uk else f'Does the {t} badge belong to {subject}, despite {d}?'))
            else:
                aside=f'відкинувши позначку {d}' if uk else f'excluding the {d} badge'
                focus=f'чи має {subject} позначку {t}' if uk else f'is the {t} badge held by {subject}'
                queries.update(hardfirst=aside+', '+focus+'?', hardlast=focus+', '+aside+'?')
            for form,q in queries.items():
                prompt = text+'\n'+q
                rows.append(dict(id=f'{group}/{lang}/{j}/{form}', group_id=group, world_id=group,
                    subject='logic', split=split, licence='CC0-1.0', answer=signs[j],
                    formal=formal+f'; q_logic({subject}, {t}) => {signs[j]}.',
                    question_end=len(prompt.encode()), statement_ends=ends, statements=statements,
                    prompt=prompt+'\n'+('Відповідь:' if uk else 'Answer:'),
                    question=['q_logic',dict(who=subject,trait=t)], wording=dict(language=lang,writer='program:roles13721'),
                    form=form, incidental=d if form!="plain" else None, side=j))
data = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
(dest/(split+'.jsonl.gz')).write_bytes(gzip.compress(data.encode(),mtime=0))
