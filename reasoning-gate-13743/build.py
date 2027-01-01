"""Disjoint worlds for retry fitting, calibration and testing."""
import gzip
import json
import random
from pathlib import Path
import sys

dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True)
split=sys.argv[2]
prefix,seed={'fit':('P',13743),'cal':('D',17343),'sealed':('L',34713),'confirm':('R',41377),'audit':('T',74313),'checksign':('G',57314)}[split]
rng=random.Random(seed)
def labels(prefix):
    return [prefix+a+b+c for a in 'aeiou' for b in 'rstn' for c in 'aeiou']
names=labels(prefix)[:24]
traits=labels(prefix.lower())[30:60]
if split in ('confirm','audit'):
    names[::2]='Nell Cato Liam Anya Oren Theo Mona Iris Alan Enzo Nina Vera'.split()
    traits[::2]='fern mist oak silk sand wood clay blue dusk gray teal snow plum leaf moss'.split()
if split=='audit':
    names[::2]='Bela Mika Dane Nola Emma Otto Jack Luka Rina Gabe Lila Finn'.split()
    traits[::2]='bead salt west dark beam pale wave yarn bold flax star silt bark rust oil'.split()
if split=='checksign':
    names[::2]='Aden Zoey Emil Isla TheoX Mira Sara Paul Elsa Moira Evan Dina'.split()
    traits[::2]='pink flint kite wind ink navy dawn violet coal acorn sky reed quartz jade light'.split()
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
    group = f'{split}13743-{i}'
    for lang in ('en','uk'):
        uk = lang == 'uk'
        parts = []
        for j,(t,x,status) in enumerate(zip(pair,bodies,signs,strict=True)):
            missing=status=='unknown' and i%2==0
            person=other if status=='unknown' and not missing else subject
            body=x
            if missing:
                x=traits[23-j] if traits[23-j] not in pair else traits[21-j]
            observed=x
            fact = f'У {person} є позначка {x}.' if uk else f'{person} has the {x} badge.'
            x=body
            neg = status == 'false' or (status == 'unknown' and i//3 >= 2)
            if uk:
                verb = 'не має позначки' if neg else 'має позначку'
                rule = f'Хто має позначку {x}, той {verb} {t}.'
            else:
                verb = 'does not have' if neg else 'has'
                rule = f'Anyone with the {x} badge {verb} the {t} badge.'
            parts.extend([('r_fact',dict(who=person,trait=observed),fact),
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
                    question=['q_logic',dict(who=subject,trait=t)], wording=dict(language=lang,writer='program:roles13743'),
                    form=form, incidental=d if form!="plain" else None, side=j))
data = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
(dest/(split+'.jsonl.gz')).write_bytes(gzip.compress(data.encode(),mtime=0))
