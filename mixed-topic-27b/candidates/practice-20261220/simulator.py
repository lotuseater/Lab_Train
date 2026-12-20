"""Original bilingual exercises on interpreting synthetic game logs."""
from collections import Counter
from fractions import Fraction as F

MAP = "drone-navigation"
SIM = "flight-simulation"


def pair(topic, family, case, variant, en, uk, answer_en, answer_uk):
    for lang, prompt, response in (("en", en, answer_en), ("uk", uk, answer_uk)):
        yield dict(topic=topic, family=family, group=f"{family}-{case:02}",
                   variant=variant, lang=lang, prompt=prompt, response=response)


def calibration(i):
    # Four logs with the same first observation and query. The second
    # observation can support either model, both models or neither.
    x = 26 + i
    y = x + (1 if i % 2 else -1) * (1 + i % 4)
    q = 26 + (5*i+3)%24
    b, k = y - x, F(y, x)
    z = (2 + i%3)*x
    candidates = {"offset": (z, z+b), "scale": (z, int(z*k)),
                  "repeat": (x, y), "conflict": (z, int(z*k)+b)}
    for tag, (x2, y2) in candidates.items():
        observations = [(x, y), (x2, y2)]
        if i % 5 < 2:
            observations.reverse()
        log = ", ".join(map(str, observations))
        shift, ratio = q+b, q*k
        if tag == "offset":
            en = f"Only the offsets agree. b = {b}, so h = {shift} m."
            uk = f"Збігаються лише різниці. b = {b}, отже, h = {shift} м."
        elif tag == "scale":
            en = f"Only the ratios agree. k = {k}, so h = {ratio} m."
            uk = f"Збігаються лише відношення. k = {k}, отже, h = {ratio} м."
        elif tag == "repeat":
            en = f"Both fit the repeated pair. b = {b} gives {shift} m and k = {k} gives {ratio} m."
            uk = f"Пара повторюється. Підходять обидві моделі. За b = {b} маємо {shift} м, за k = {k} маємо {ratio} м."
        else:
            en = f"No solution. The offsets ({b}, {y2-x2}) and ratios ({k}, {F(y2,x2)}) both vary."
            uk = f"Розв’язку немає. Різниці ({b}, {y2-x2}) і відношення ({k}, {F(y2,x2)}) змінюються."
        yield from pair(MAP, "height-model", i, tag,
            f"A virtual drone logs exact pairs (reading x, height h) in metres: {log}. "
            f"Only h = x + b and h = kx are allowed, each with a fixed parameter. "
            f"For x = {q} m, list all possible heights or report a contradiction.",
            f"Віртуальний дрон записав точні пари (показ x, висота h) у метрах: {log}. "
            f"Допустимі лише моделі h = x + b і h = kx зі сталим параметром. "
            f"Для x = {q} м назви всі можливі висоти або вкажи на суперечність.", en, uk)


def frames(i):
    p = (i-12, 6-i%5, i%7-3)
    delta = ((5+i)*(-1)**i, (1+i%4)*(-1)**(i//2), (1+i%3)*(-1)**(i//3))
    q = tuple(a+b for a,b in zip(p, delta))
    for frame, en, uk in (("ned", "north, east, down", "північ, схід, униз"),
                          ("enu", "east, north, up", "схід, північ, угору")):
        for direction, sign in (("PQ", 1), ("QP", -1)):
            a, b, c = (sign*d for d in delta)
            result = (b, a, -c) if frame == "ned" else (a, b, c)
            why = "Swap the first two entries and negate the third." if frame == "ned" else "The axes already match."
            reason = "Міняємо місцями перші дві складові та змінюємо знак третьої." if frame == "ned" else "Порядок і напрямки осей уже збігаються."
            start, end = direction
            difference = f"{end} − {start} = {(a,b,c)}."
            yield from pair(MAP, "park-axes", i, frame+"-"+direction.lower(),
                f"A drone game marks two trees P = {p}, Q = {q} in metres ({en}). "
                f"Give the displacement from {start} to {end} in (east, north, up).",
                f"У грі з дроном позначено два дерева P = {p}, Q = {q}. Координати в метрах ({uk}). "
                f"Знайди вектор переміщення від {start} до {end} у порядку «схід, північ, угору».",
                f"{result} m. {difference} {why}", f"{result} м. {difference} {reason}")


def copies(i):
    # Same displayed values. In particular, AAABC and AABBC have the
    # same number of distinct IDs but different variances of the mean.
    x, y = 3+i, 35+i%7
    for ids in ("ABCDE", "AAABC", "AABBC", "AAAAB"):
        labels = ids.translate(str.maketrans("ABCDE", "ABCDE"[i%5:]+"ABCDE"[:i%5]))
        entries = list(zip(labels, (x,x,x,x,y)))
        entries = entries[i%5:] + entries[:i%5]
        log = ", ".join(f"{key}={v}" for key, v in entries)
        counts = sorted(Counter(ids).values(), reverse=True)
        count_text = "+".join(f"{n}²" for n in counts)
        mean = F(4*x+y, 5)
        factor = F(sum(n*n for n in counts), 25)
        expr = f"({count_text})V/25 = {factor} V."
        yield from pair(MAP, "map-copies", i, ids.lower(),
            f"A drone mapping game stores five readings of one coordinate in metres: {log}. "
            "Different IDs are independent with variance V, even if displayed values coincide. "
            "Repeated IDs are exact copies. Give the mean over all five rows and its variance.",
            f"У грі з дроном збережено п’ять вимірів однієї координати в метрах: {log}. "
            "Виміри з різними позначками незалежні, дисперсія кожного дорівнює V. Значення можуть збігатися. "
            "Однакові позначки означають точні копії. Знайди середнє за всіма п’ятьма записами та його дисперсію.",
            f"Mean {mean} m. Square each ID’s total weight to get the variance {expr}",
            f"Середнє {mean} м. Підносимо до квадрата сумарну вагу кожного виміру. Дисперсія {expr}")


def sampling(i):
    dt = (40, 50, 125, 200)[i%4]
    start, n = (i+1)*dt, 4+i//4
    grid = [start+j*dt for j in range(n+1)]
    end = grid[-1]
    missed, doubled = grid[1+i%(n-1)], grid[1+(i+1)%(n-1)]
    damaged = sorted([t for t in grid if t != missed] + [doubled])
    for tag, times in (("full", grid), ("short", grid[:-1]), ("damaged", damaged)):
        for closed in (True, False):
            window = f"[{start}, {end}" + ("]" if closed else ")")
            variant = tag + ("-closed" if closed else "-open-right")
            missing = [missed] if tag == "damaged" else ([end] if tag == "short" and closed else [])
            duplicate = [doubled] if tag == "damaged" else []
            extra = [end] if tag != "short" and not closed else []
            yield from pair(SIM, "time-grid", i, variant,
                f"A flight simulator should log one sample every {dt} ms starting at {start} ms "
                f"over {window} ms. Observed times in ms: {times}. List missing, duplicated and out-of-window times separately.",
                f"Симулятор польоту має записувати по одному відліку кожні {dt} мс від моменту {start} мс "
                f"на проміжку {window} мс. Часові позначки в мс: {times}. Окремо переліч пропущені, повторені та поза межами проміжку.",
                f"Missing {missing}, duplicated {duplicate}, outside {extra} (ms). Expected {n+int(closed)} distinct times.",
                f"Пропущені {missing}, повторені {duplicate}, поза межами {extra} (мс). Очікувана кількість різних позначок — {n+int(closed)}.")


def integration(i):
    # Disjoint from travel-distance (2..13). Group by unordered magnitudes.
    a, b = [(x, y) for x in range(14, 20) for y in range(x, x+4)][i]
    if i % 5 < 2:
        a, b = b, a
    t = 2*(1+i%5)
    for tag, u, v in (("pp", a, b), ("pn", a, -b), ("np", -a, b), ("nn", -a, -b)):
        displacement = F((u+v)*t, 2)
        error = u*t-displacement
        if u*v < 0:
            zero = F(u*t, u-v)
            distance = (abs(u)*zero + abs(v)*(t-zero))/2
            en = f"Split the area under the speed graph at the reversal ({zero} s)."
            uk = f"Розділяємо площу під графіком модуля швидкості в момент зміни напрямку ({zero} с)."
        else:
            distance = abs(displacement)
            en = "There is no reversal."
            uk = "Напрямок не змінюється."
        yield from pair(SIM, "signed-step", i, tag,
            f"In a flight game, motion is along one axis. Signed velocity varies linearly from {u} to {v} m/s in {t} s. "
            "Give signed displacement, distance travelled and the displacement error of one forward Euler step (estimate minus exact).",
            f"У симуляторі польоту проєкція швидкості на вісь змінюється лінійно від {u} до {v} м/с за {t} с. "
            "Рух відбувається вздовж цієї осі. Знайди проєкцію переміщення, шлях і похибку переміщення за один крок явного методу Ейлера (оцінка мінус точне значення).",
            f"Mean velocity × time gives {displacement} m. {en} Distance {distance} m. Euler gives {u*t} m, so the error is {error} m.",
            f"Середня проєкція швидкості, помножена на час, дає {displacement} м. {uk} Шлях {distance} м. Метод Ейлера дає {u*t} м, тож похибка становить {error} м.")


def rows():
    for i in range(24):
        for family in (calibration, frames, copies, sampling, integration):
            yield from family(i)
