"""One designated first terminal per changed view with balanced surface forms."""
import random
from generate import read,save,assemble

def focused():
    rng=random.Random(3441)
    for i,r in enumerate(read('train/train')):
        # Two alternative views of each world, balanced across edit types.
        if (i%4-(i//64)%4)%4>=2:
            yield r
            continue
        fields=r['formal'].split('; ')
        ends=[0]+r['statement_ends']
        raw=r['prompt'].encode()
        parts=[raw[a:b].decode().strip() for a,b in zip(ends,ends[1:])]
        # Select one of the two rules that conclude the queried trait.
        goal=fields[-1].split(', ')[1][:-1]
        choices=[j for j,f in enumerate(fields[:-1]) if f.endswith(', '+goal+')')]
        assert len(choices)==2
        j=rng.choice(choices)
        rule=fields.pop(j)
        a=rule.split('(')[1].split(',')[0]
        neg=rule.startswith('r_ifnot')
        en=r['language']=='en'
        rhs=(('not ' if en else 'не ') if neg else '')+goal
        rev=(i%4-(i//64)%4)%4
        phrase=([f'If {a} then {rhs}',f'{rhs} follows from {a}'] if en else
                [f'Якщо {a} то {rhs}',f'{rhs} випливає з {a}'])[rev]
        parts.pop(j)
        yield assemble(r,[phrase+' .']+parts,[rule]+fields,raw[ends[-1]:].decode(),0)

save('focus/train',focused())
