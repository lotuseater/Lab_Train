"""Paired original exercises with exact rational probabilities."""
from fractions import Fraction as Q
from random import Random
from math import comb


def examples():
    for x,y in Random(1215).sample([(x,y) for x in range(3,17) for y in range(2,15) if x!=y],80):
        n=x+y
        def pair(family,en,uk,a,b):
            key=f'chance/{family}/{x}-{y}'
            yield 'probability','en',en,a,key
            yield 'probability','uk',uk,b,key
        p=Q(x*y,comb(n,2))
        assert p==2*Q(x,n)*Q(y,n-1)
        yield from pair('without-replacement',
            f'Of {n} cards, {x} are green and {y} blue. Draw two uniformly without replacement. What is the chance of different colours?',
            f'У колоді зелених карток — {x}, синіх — {y}. Навмання витягаємо дві без повернення. Яка ймовірність, що кольори різні?',
            f'There are {x*y} mixed pairs among C({n},2) = {comb(n,2)} equally likely pairs. The probability is {p}.',
            f'Серед C({n},2) = {comb(n,2)} рівноймовірних пар маємо {x*y} різноколірних. Імовірність дорівнює {p}.')
        p=Q(3*x,3*x+y)
        yield from pair('conditioning',
            f'A parcel comes from shop A with probability {x}/{n}, otherwise from B. A uses paper wrapping 75% of the time and B 25%. Given paper, what is the probability it came from A?',
            f'Посилка надходить із крамниці A з імовірністю {x}/{n} або з крамниці B з імовірністю {y}/{n}. У крамниці A в папір загортають 75% посилок, у B — 25%. Яка ймовірність, що посилка в папері з A?',
            f'Weight the prior odds {x}:{y} by the likelihood ratio 3. The posterior is {3*x}/({3*x} + {y}) = {p}.',
            f'Початкове відношення шансів {x}:{y} множимо на 3. Шукана ймовірність — {3*x}/({3*x} + {y}) = {p}.')
        p=1-Q(y,n)**3
        yield from pair('independence',
            f'A spinner has {n} equal sectors, {x} marked. In three independent spins, what is the probability of at least one marked result?',
            f'Колесо має {n} однакових секторів, з них позначено {x}. Яка ймовірність потрапити в позначений сектор хоч раз за три незалежні обертання?',
            f'Each spin misses with probability {y}/{n}. Subtract three misses from certainty to get 1 − ({y}/{n})³ = {p}.',
            f'Імовірність промаху за одне обертання дорівнює {y}/{n}. Тому відповідь — 1 − ({y}/{n})³ = {p}.')
        yield from pair('expectation',
            f'A delivery takes {x} minutes with probability 2/3 and {y} minutes otherwise. What is its expected duration, and is that a possible single delivery time?',
            f'Доставка триває {x} хв з імовірністю 2/3, а в інших випадках — {y} хв. Який середній час очікування за такого розподілу? Чи може одна доставка тривати саме стільки?',
            f'(2 × {x} + {y})/3 = {Q(2*x+y,3)} minutes. No, the mean lies strictly between the two possible times.',
            f'(2 × {x} + {y})/3 = {Q(2*x+y,3)} хв. Ні, середнє лежить строго між двома можливими значеннями.')
