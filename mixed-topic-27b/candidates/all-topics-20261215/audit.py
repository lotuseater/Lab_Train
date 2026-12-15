"""Validate selected arithmetic examples directly from their prompts.

repair(row) is a pure transform on the sealed source row. The final assembler
owns IDs, normalized prompt hashes, provenance and split assignment.
"""
from collections import Counter
from fractions import Fraction
import json
import re

MATH = {'A1','G1','L5','M2','M3','M4','F1','F2','F3','F4','F5','F6'}
TARIFF = re.compile(r'courier|кур.єр|тариф|tariff|прайс|price|cost|fee|вартіст|fare|charge', re.I)
NUMBER = re.compile(r'(?<!\w)\d+')


def integer_args(pattern, prompt):
    m = re.fullmatch(pattern, prompt)
    if not m:
        raise ValueError(f'Unexpected math template {prompt!r}')
    return tuple(map(int, m.groups()))


def math_result(group, prompt):
    """Recompute every scalar/vector with units, using exact rational arithmetic."""
    q, marker = prompt.split('\n')
    if marker not in ('Answer: ?', 'Відповідь: ?'):
        raise ValueError('Unexpected answer format')
    uk = marker.startswith('В')
    if group == 'A1':
        a,b,c = integer_args(r'\((\d+) \+ (\d+)\) \* (\d+) = \?',q)
        result = (a+b)*c
        work = f'{a} + {b} = {a+b}\n{a+b} * {c} = {result}'
    elif group == 'G1':
        a,b = integer_args(r'rectangle: a=(\d+) m; b=(\d+) m; area=\? m\^2',q)
        if uk:
            q = f'Знайди площу прямокутника зі сторонами {a} м і {b} м. Подай відповідь у м².'
        result = f'{a*b} м²' if uk else f'{a*b} m^2'
        work = f'S = {a} * {b} = {a*b}'
    elif group == 'L5':
        a,d,k = integer_args(r'S\(n\)=n\*\(2\*(\d+)\+\(n-1\)\*(\d+)\)/2; k=(\d+); S\(k\+1\)-S\(k\)=\?',q)
        def total(n):
            return Fraction(n*(2*a+(n-1)*d), 2)
        result = total(k+1)-total(k)
        work = f'S(k+1) - S(k) = {a} + {k} * {d} = {result}'
    elif group == 'M2':
        a,b,_,x = integer_args(r"f\(x\)=(\d+)\*x\^2\+(\d+)\*x\+(\d+); f'\((-?\d+)\)=\?",q)
        result = 2*a*x+b
        work = f"f'(x) = {2*a}x + {b}\nf'({x}) = {2*a} * ({x}) + {b} = {result}"
    elif group == 'M3':
        x,a,b,c,d = integer_args(r'lim\(x->(\d+)\) \((\d+)\*x\^2\+(\d+)\*x-(\d+)\)/\(x-(\d+)\) = \?',q)
        if x != d or a*x*x+b*x != c:
            raise ValueError('Limit is not a removable discontinuity')
        result = 2*a*x+b
        work = (f'{a}x² + {b}x - {c} = (x - {d})({a}x + {a*d+b})\n'
                f'lim(x->{x}) ({a}x + {a*d+b}) = {result}')
    elif group == 'M4':
        a,b,_,t = integer_args(r'x\(t\)=(\d+)\*t\^2\+(\d+)\*t\+(\d+); v\((-?\d+)\)=\? m/s; \[x\]=m; \[t\]=s',q)
        result = f'{2*a*t+b} m/s'
        work = f"v(t) = x'(t) = {2*a}t + {b}\nv({t}) = {2*a} * ({t}) + {b} = {result}"
    elif group == 'F1':
        v,t = integer_args(r'v\(t\)=(\d+) m/s; t=0\.\.(\d+) s; s=\? m',q)
        result = f'{v*t} m'
        work = f's = v * t = {v} * {t} = {result}'
    elif group == 'F2':
        u,t,v = integer_args(r'linear v\(t\): \(t/s,v/\(m/s\)\)=\(\(0,(\d+)\),\((\d+),(\d+)\)\); displacement=\? m',q)
        if uk:
            q = f'Швидкість лінійно змінюється від {u} м/с до {v} м/с за {t} с. Знайди переміщення в метрах.'
        result = f'{Fraction((u+v)*t,2)} ' + ('м' if uk else 'm')
        work = f'Δx = (v₀ + v₁) * Δt / 2 = ({u} + {v}) * {t} / 2 = {result}'
    elif group == 'F3':
        u,a,t = integer_args(r'v_0=(\d+) m/s; a=(\d+) m/s\^2; t=(\d+) s; v\(t\)=\? m/s',q)
        result = f'{u+a*t} m/s'
        work = f'v = v₀ + a * t = {u} + {a} * {t} = {result}'
    elif group == 'F4':
        a,b,c,d = integer_args(r'A=\((\d+),(\d+)\) m; B=\((\d+),(\d+)\) m; B-A=\? m',q)
        result = f'({c-a},{d-b}) m'
        work = f'B - A = ({c} - {a}, {d} - {b}) m'
    elif group == 'F5':
        m,a = integer_args(r'm=(\d+) kg; a=(\d+) m/s\^2; F=\? N',q)
        result = f'{m*a} N'
        work = f'F = m * a = {m} * {a} = {result}'
    elif group == 'F6':
        f,a,b = integer_args(r'F_1=(\d+) N; l_1=(\d+) m; l_2=(\d+) m; F_1\*l_1=F_2\*l_2; F_2=\? N',q)
        result = f'{Fraction(f*a,b)} N'
        work = f'F₂ = F₁ * l₁ / l₂ = {f} * {a} / {b} = {result}'
    else:
        raise ValueError(group)
    return q + '\n' + marker, work + '\n' + marker[:-1] + str(result)


def tariff_result(prompt):
    """Read the three price bands, then solve the question without consulting the target."""
    parts = prompt.split('. ')[2 if prompt.startswith('Нижче — прайс.') else 1:]
    mid,high,low = parts[:3]
    question = ' '.join(parts[3:])
    lo,hi,rate = map(int, NUMBER.findall(mid))
    limit,base = map(int, NUMBER.findall(low))
    x, = map(int, NUMBER.findall(question))
    above = list(map(int, NUMBER.findall(high)))
    if limit!=lo or lo>hi or above[0]!=hi:
        raise ValueError('Inconsistent intervals')
    if len(above)==2:
        if above[1]!=hi:
            raise ValueError('Invalid cap')
        extra = 0
    elif high.startswith(('Above ','Понад ','Якщо ')):
        if above[1]!=hi:
            raise ValueError('Invalid upper threshold')
        extra = above[2]
    else:
        if above[2]!=hi or (len(above)==4 and above[3]!=rate):
            raise ValueError('Invalid marginal price')
        extra = above[1]
    per_unit = 'for every' in low or 'за кожну' in low
    if 'inside' in question or 'у межах' in question:
        labels = ('below','inside','above') if 'inside' in question else ('нижче','у межах','вище')
        result = labels[0 if x<lo else 2 if x>hi else 1]
    elif x<lo:
        result = str(x*base if per_unit else base)
    else:
        result = str(min(x,hi)*rate + max(0,x-hi)*extra)
    return result


def polish_tariff(q):
    for old,new in (
        ('For a weight shorter than','For a weight below'),
        ('For a volume shorter than','For a volume below'),
        ('Кур\'єрська служба має писаний прайс.', 'Ось тарифи кур’єрської служби.'),
        ('Одне слово: нижче, у межах або вище.', 'Вибери лише один варіант відповіді.'),
        ('Відповідай одним із трьох: нижче, у межах, вище.', 'Вибери один варіант.'),
        ('Яка тоді тариф?', 'Скільки потрібно заплатити?'),
        ('тариф стала:', 'тариф фіксований:'),
        ('кількість не менша', 'об’єм не менший'),
        ('кількість менша', 'об’єм менший'),
        ('Кількість менша', 'Об’єм менший'),
        ('кількість більша', 'об’єм більший'),
        ('кількість', 'об’єм'), ('Кількість', 'Об’єм'),
        (' м3', ' м³'), (' m3', ' m³'),
    ):
        q = q.replace(old,new)
    if 'об’єм не менший' in q:
        q = q.replace('і не більша','і не більший')
    q = re.sub(r'Понад (\d+ (?:км|кг|м³)) величина «[^»]+» не зростає й лишається такою, як рівно за \1\.',
               r'Понад \1 плата залишається такою самою, як за \1.',q)
    q = re.sub(r'Нижче (\d+) (км|кг|м³) ставка менша: (\d+) за кожну одиницю величини «[^»]+»',
               r'Якщо менше ніж \1 \2, ставка становить \3 за \2',q)
    return q


def category(row):
    if row.get('topic') != 'logic-probability-reasoning':
        return None
    if row.get('fact_group') in MATH and row.get('fact_namespace')=='math-train-20261111':
        return row['fact_group']
    if row.get('source_id','').startswith('reason-') and TARIFF.search(row['prompt']):
        return 'tariff'
    return None


def repair(row):
    group = category(row)
    if not group:
        return row
    if group=='tariff':
        response = tariff_result(row['prompt'])
        prompt = polish_tariff(row['prompt'])
    else:
        prompt,response = math_result(group,row['prompt'])
    if prompt==row['prompt'] and response==row['response']:
        return row
    return dict(row, prompt=prompt, response=response)


if __name__ == '__main__':
    import sys
    counts = Counter()
    prompts = set()
    families = set()
    for line in open(sys.argv[1],encoding='utf-8'):
        row = json.loads(line)
        group = category(row)
        if not group:
            continue
        updated = repair(row)
        counts[group]+=1
        counts['checked']+=1
        counts['prompts_revised']+=int(updated['prompt']!=row['prompt'])
        counts['answers_revised']+=int(updated['response']!=row['response'])
        old = row['response'].splitlines()[-1]
        new = updated['response'].splitlines()[-1]
        if group in {'F2','G1'}:
            new = new.replace(' м²',' m^2').replace(' м',' m')
        if old != new:
            counts['wrong_label']+=1
            if counts['wrong_label'] <= 4:
                print(row['source_id'],row['prompt'],old,new)
        prompts.add(updated['prompt'])
        families.add((group,row.get('fact_key',row['prompt'])))
    print(json.dumps(dict(counts,unique_prompts=len(prompts),unique_keys=len(families)),sort_keys=True))
