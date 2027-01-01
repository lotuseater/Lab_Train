"""Standalone bilingual evaluation only, grouped by shared premises."""
import gzip
import json
import random
import sys
from pathlib import Path

dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True)
rng = random.Random(13613)
rows = {k: [] for k in ('direct', 'front', 'novel', 'missing', 'contrast', 'partial')}
for i in range(16):
    a, b = rng.sample('Nelin Vira Kelva Daren Mira Loran Sarev Yana Oren Pavo'.split(), 2)
    x, y, z, w = rng.sample('opal lilac chalk flint brick aqua topaz zinc pine plum aspen sienna cobalt flax jadeite elm'.split(), 4)
    order = rng.sample(range(4), 4)
    for uk in (False, True):
        lang = 'uk' if uk else 'en'
        def fact(n, t):
            return ('r_fact', dict(who=n, trait=t),
                    f'У {n} є позначка {t}.' if uk else f'{n} has the {t} badge.')

        def rule(t, neg):
            if uk:
                verb = 'не має позначки' if neg else 'має позначку'
                text = f'Хто має позначку {t}, той {verb} {z}.'
            else:
                verb = 'does not have' if neg else 'has'
                text = f'Anyone with the {t} badge {verb} the {z} badge.'
            return ('r_ifnot' if neg else 'r_if', dict(trait=t, trait2=z), text)

        parts = [fact(a, x), fact(b, y), rule(x, i % 2), rule(y, 1 - i % 2)]
        statements, ends, prefix = [], [], ''
        for k in order:
            op, fields, text = parts[k]
            statements.append([op, fields])
            prefix += (' ' if prefix else '') + text
            ends.append(len(prefix.encode()))
        group = f'n13613-{i}'
        for j, n in enumerate((a, b)):
            questions = [
                f'Чи є у {n} позначка {z}?' if uk else f'Does {n} have the {z} badge?',
                f'Позначка {z} є у {n}?' if uk else f'Is the {z} badge held by {n}?',
                f'Позначку {z} має {n}?' if uk else f'Is {z} a badge of {n}?',
                f'Позначка {w} є у {n}?' if uk else f'Is the {w} badge held by {n}?',
                f'Окрім {z} чи є у {n} позначка {w}?' if uk else f'Besides {z} does {n} have the {w} badge?',
                f'Позначка {z} є у {n}?' if uk else f'Is the {z} badge held by {n}?',
            ]
            for split, q in zip(rows, questions, strict=True):
                trait = w if split in ('missing', 'contrast') else z
                answer = 'unknown' if trait == w else ('false' if (i+j) % 2 else 'true')
                # Replace the queried person's fact with an unrelated one.
                facts, offsets, body = statements, ends, prefix
                if split == 'partial':
                    facts, offsets, body = [], [], ''
                    for k in order:
                        op, fields, text = fact(n, w) if k == j else parts[k]
                        facts.append([op, fields])
                        body += (' ' if body else '') + text
                        offsets.append(len(body.encode()))
                    answer = 'unknown'
                formal = '; '.join(op+'('+', '.join(f.values())+')' for op, f in facts)
                text = body+'\n'+q
                rows[split].append(dict(id=f'{group}/{split}/{n}/{lang}', world_id=group,
                    group_id=group, subject='logic', split=split, licence='CC0-1.0', answer=answer,
                    formal=formal+f'; q_logic({n}, {trait}) => {answer}.', question_end=len(text.encode()),
                    statement_ends=offsets, prompt=text+'\n'+('Відповідь:' if uk else 'Answer:'),
                    statements=facts, question=['q_logic', dict(who=n, trait=trait)],
                    wording=dict(language=lang, writer='program:n13613')))
for split, records in rows.items():
    data = ''.join(json.dumps(r, sort_keys=True)+'\n' for r in records)
    (dest/(split+'.jsonl.gz')).write_bytes(gzip.compress(data.encode(), mtime=0))
