"""Paired English and Ukrainian tasks with computed outputs and reproducible fixtures.

The examples are original synthetic train items. Group IDs join translations.
Keeping related tasks in the same split does not make other seeds of the same
template independent tests. No external commands or user programs run here.
"""
from datetime import date, timedelta
from itertools import accumulate
from pathlib import PurePosixPath
from random import Random
import csv
import io
import json

_WORDS = "oak lime elm maple pine ash iris plum reed fern kiwi larch rose moss lilac cedar birch poppy basil mint".split()
_TAGS = "api ui jobs sync cache mail core files feeds stats orders books sales teams reports notes items events".split()
_UA = "кіт міст дуб гай річка мова дім сад вітер дзенькіт хліб ліс папір їжак місто луг сосна небо зоря роса".split()


def _py(r, i):
    """Each item has a question, an output or expression, and a short explanation."""
    x = r.sample(range(-20, 30), 7 + i % 4)
    start, end = r.randrange(3), r.randrange(1, 4)
    step = 2 + i % 2
    yield ("What does this Python slice return?", "Що повертає цей зріз у Python?",
           f"x = {x}\nx[{start}:-{end}:{step}]",
           repr(x[start:-end:step]),
           f"Start at index {start}, advance by {step} and stop before index {len(x)-end}.",
           f"Починаємо з індексу {start}, крок дорівнює {step}. Індекс {len(x)-end} уже не входить до зрізу.")
    words = r.sample(_WORDS, 5)
    stream = r.choices(words, k=7) + [words[0], words[-1]]
    result = list(dict.fromkeys(stream))
    yield ("Give a Python expression that removes duplicates and preserves first occurrences.",
           "Яким виразом у Python прибрати повтори й зберегти порядок першої появи слів?",
           f"words = {stream}", "list(dict.fromkeys(words))",
           f"The dictionary keeps insertion order. The result is `{result}`.",
           f"Словник зберігає порядок додавання ключів. Отримаємо `{result}`.")
    items = [(name, r.randrange(5)) for name in words]
    result = sorted(items, key=lambda pair: (-pair[1], pair[0]))
    yield ("Sort by score descending, then by name ascending. Give one Python expression.",
           "Відсортуй за спаданням балів, а за однакових балів — за назвою від А до Я. Напиши один вираз Python.",
           f"scores = {items}", "sorted(scores, key=lambda p: (-p[1], p[0]))",
           f"Negate only the score. The result is `{result}`.",
           f"Змінюємо знак лише в кількості балів. Результат — `{result}`.")
    a, b = -r.randint(20, 390), r.randint(3, 19)
    q, rem = divmod(a, b)
    yield ("Predict the tuple returned by Python.", "Який кортеж поверне Python?",
           f"divmod({a}, {b})", repr((q, rem)),
           f"Floor division gives {q} and {a} = {q} × {b} + {rem}.",
           f"Частку округлюємо вниз до {q}. Перевірка дає {a} = {q} × {b} + {rem}.")
    old, new = r.sample(range(11, 97), 2)
    count = r.randint(2, 5)
    yield ("Why do all rows change? Give the resulting list and an independent-row fix.",
           "Чому змінилися всі рядки? Покажи результат і спосіб створити незалежні рядки.",
           f"grid = [[{old}]] * {count}\ngrid[0][0] = {new}\nprint(grid)",
           repr([[new]] * count),
           f"The rows share one inner list. Initialize with `grid = [[{old}] for _ in range({count})]`.",
           f"Усі рядки посилаються на один список. Створи їх окремо через `grid = [[{old}] for _ in range({count})]`.")
    costs = [r.randint(2, 99) for _ in range(3+i%3)]
    delta = r.randint(1, 9)
    yield ("What does Python print on the last line? Explain both lists.",
           "Що виведе останній рядок Python? Поясни обидва списки.",
           f"g = (n + {delta} for n in {costs})\nprint(list(g), list(g))",
           f"{[v+delta for v in costs]} []",
           "The first call consumes the generator. The second has no remaining values.",
           "Перший виклик вичерпує генератор, тому другий повертає порожній список.")
    values = [None, 0, *r.sample(range(-7, 14), 4), None]
    r.shuffle(values)
    kept = [v for v in values if v is not None]
    yield ("Remove only None from this Python list. Keep all zeros. Give one expression.",
           "Вилучи зі списку Python лише None, збережи всі нулі. Дай один вираз.",
           f"data = {values}", "[v for v in data if v is not None]",
           f"An ordinary truth test would drop zero. This yields `{kept}`.",
           f"Звичайна перевірка істинності відкинула б і нуль. Тут отримаємо `{kept}`.")
    names, vals = r.sample(_WORDS, 4), r.sample(range(1, 99), 3)
    yield ("What pairs does this Python code produce? How could I reject unequal lengths in Python 3.10+?",
           "Які пари утворить цей код? Як у Python 3.10+ виявити різну довжину списків?",
           f"names = {names}\nvalues = {vals}\nlist(zip(names, values))",
           repr(list(zip(names, vals))),
           f"`zip` stops at the shorter input and skips `{names[-1]}`. Use `list(zip(names, values, strict=True))` to raise `ValueError`.",
           f"`zip` зупиняється на коротшому списку й пропускає `{names[-1]}`. Вираз `list(zip(names, values, strict=True))` викличе `ValueError`.")
    nums = [r.randint(1, 12) for _ in range(6)]
    total = r.randrange(2, 27)
    yield ("Compute the output of this running total, including the initial value.",
           "Обчисли накопичувальні суми разом із початковим значенням.",
           f"from itertools import accumulate\nlist(accumulate({nums}, initial={total}))",
           repr(list(accumulate(nums, initial=total))),
           f"The first entry is {total}. Each later entry adds the next number.",
           f"Першим іде {total}. Далі щоразу додаємо наступне число.")
    word = r.choice(_UA) + ":" + r.choice(_WORDS) + "!"
    yield ("What does Python 3 print for these two lengths?",
           "Які дві довжини виведе Python 3?",
           f"s = {word!r}\nprint(len(s), len(s.encode('utf-8')))",
           f"{len(word)} {len(word.encode())}",
           "The first length counts Unicode code points. Each Cyrillic letter here uses two UTF-8 bytes.",
           "Перша довжина рахує кодові точки Unicode. Кожна кирилична літера тут займає два байти в UTF-8.")
    labels = r.sample(_TAGS, 3)
    d1, d2 = {labels[0]: 1, labels[1]: i+3}, {labels[1]: -i-1, labels[2]: 9}
    yield ("Which mapping does the Python 3.9+ dictionary union produce?",
           "Який словник дасть об’єднання в Python 3.9+?",
           f"left = {d1}\nright = {d2}\nleft | right",
           repr({**d1, **d2}),
           f"The right operand supplies the final value for `{labels[1]}`.",
           f"Значення для спільного ключа `{labels[1]}` беремо з правого словника.")
    text = f"{words[1]},{words[2]} {i+2}"
    line = f'{i+11},"{text}",ok'
    fields = next(csv.reader(io.StringIO(line)))
    yield ("What fields does the Python CSV reader produce here?",
           "На які поля розділить цей рядок модуль csv у Python?",
           f"import csv\nnext(csv.reader([{line!r}]))", repr(fields),
           "The comma inside the quoted field belongs to that field.",
           "Кома всередині лапок належить другому полю.")
    lim = i+2
    data = [{"id": k, "count": v} for k,v in zip(labels, [lim, lim+2, lim-1])]
    r.shuffle(data)
    raw = json.dumps(data,separators=(",",":"))
    result = [v["id"] for v in data if v["count"] >= lim]
    yield (f"Given this JSON string, select IDs whose count is at least {lim}. Use the imported module.",
           f"Із рядка JSON вибери ідентифікатори з count не менше {lim}. Використай імпортований модуль.",
           f"import json\nraw = {raw!r}", f"[row['id'] for row in json.loads(raw) if row['count'] >= {lim}]",
           f"The inclusive comparison keeps `{result}` in input order.",
           f"Включаємо граничне значення. У початковому порядку маємо `{result}`.")
    names = [f"{n}_{i+1}.csv" for n in labels]
    path = PurePosixPath("work", words[2], names[0]+".gz")
    yield ("Predict the tuple. Does the path have to exist?",
           "Передбач результат. Чи має такий шлях існувати?",
           f"from pathlib import PurePosixPath\np = PurePosixPath({str(path)!r})\n(p.stem, p.suffixes)",
           repr((path.stem,path.suffixes)),
           "No. These are lexical operations. The stem drops only the final suffix.",
           "Ні. Це операції з текстом шляху. Від основи імені відкидаємо лише останнє розширення.")
    values = r.sample(range(2, 80), 4)
    yield ("Which values do the callbacks return? How do I capture a different value for each?",
           "Що повернуть ці функції? Як зберегти окреме значення для кожної?",
           f"fs = [lambda: n for n in {values}]\n[f() for f in fs]",
           repr([values[-1]]*len(values)),
           f"All functions read the same final binding. Write `[lambda n=n: n for n in {values}]`.",
           f"Усі функції читають останнє значення однієї змінної. Запиши `[lambda n=n: n for n in {values}]`.")
    attrs = r.sample(_TAGS,4)
    x1,x2=attrs[:3],attrs[2:]
    yield ("Find the sorted names present only in the first set.",
           "Знайди назви, які є лише в першій множині, і відсортуй їх.",
           f"a = set({x1})\nb = set({x2})\nsorted(a - b)",
           repr(sorted(set(x1)-set(x2))),
           f"Set difference removes the shared item `{attrs[2]}`.",
           f"Різниця множин вилучає спільний елемент `{attrs[2]}`.")
    nums = sorted(r.sample(range(3, 56),5))
    n = nums[i % len(nums)]
    row = sorted([*nums, n, n])
    yield ("Give the two insertion points returned by Python.",
           "Які два індекси для вставки поверне Python?",
           f"from bisect import bisect_left, bisect_right\na = {row}\n(bisect_left(a, {n}), bisect_right(a, {n}))",
           repr((row.index(n),row.index(n)+row.count(n))),
           f"The first index comes before all copies of {n}, the second after them.",
           f"Перший індекс стоїть перед усіма входженнями числа {n}, другий — після них.")
    x, y = r.sample(range(1, 11), 2)
    k = i + 17
    answer = [x + j*y for j in range((k-x+y-1)//y)]
    yield ("What list does this range produce?", "Який список утворить цей range?",
           f"list(range({x}, {k}, {y}))", repr(answer),
           f"Start at {x} and add {y} while the value is below {k}.",
           f"Починаємо з {x} і додаємо {y}, поки значення менше за {k}.")


def _python_tasks(r, i):
    for en, uk, code, out, reason, why in _py(r, i):
        prefix = "\n\n```python\n" + code + "\n```"
        answer = "`" + out + "` "
        yield en + prefix, uk + prefix, answer + reason, answer + why


def _swe(r, i):
    """Small practical design, testing and debugging problems."""
    a,b,c,d,e,f = r.sample(_TAGS, 6)
    low,high = r.randint(2,24),r.randint(45,160)
    yield (f"An API accepts integer {a}_limit values from {low} through {high}. Pick the smallest set covering each edge and its nearest invalid neighbor.",
           f"API приймає цілі значення {a}_limit від {low} до {high} включно. Добери мінімальний набір тестів для обох меж і найближчих недопустимих значень.",
           f"Accept {low} and {high}. Reject {low-1} and {high+1}. These four checks expose off-by-one errors at both ends.",
           f"Прийняти {low} і {high}, відхилити {low-1} і {high+1}. Ці чотири перевірки виявляють помилку на одиницю з обох боків.")
    offset,page,total = r.randrange(0,8),r.randint(5,25),r.randint(60,192)
    start = page*offset
    stop = min(total,start+page)
    ids = f"{start}–{stop-1}" if start<total else "∅"
    yield (f"The {a} table has consecutive IDs 0 through {total-1}. Page numbers start at zero, with {page} records per page, sorted by ID. Which IDs belong on page {offset}?",
           f"У таблиці {a} послідовні ID від 0 до {total-1}. Нумерація сторінок починається з нуля, на кожній до {page} записів за зростанням ID. Які ID на сторінці {offset}?",
           f"{ids}. The offset is {offset} × {page} = {start}. " + (f"The exclusive upper bound is {stop}." if start<total else "The offset is past the last record."),
           f"{ids}. Зсув дорівнює {offset} × {page} = {start}. " + (f"Верхня межа {stop} не входить до діапазону." if start<total else "Це вже за межами таблиці."))
    t,u,v,w = r.sample(range(2,32),4)
    branch = b if u>v else c
    yield (f"Build {a} in {t} s. After that, {b} and {c} can run in parallel for {u} and {v} s respectively. Finally {d} needs both and takes {w} s. Find the shortest build time and critical path.",
           f"Збирання {a} триває {t} с. Потім {b} і {c} можна збирати паралельно за {u} і {v} с відповідно. Модуль {d} потребує обох і збирається {w} с. Визнач мінімальний час і критичний шлях.",
           f"{t+max(u,v)+w} s via {a} → {branch} → {d}. The middle stage takes max({u}, {v}) = {max(u,v)} s.",
           f"{t+max(u,v)+w} с, шлях {a} → {branch} → {d}. Середній етап триває max({u}, {v}) = {max(u,v)} с.")
    graph=[f"{a} → {b}",f"{b} → {c}",f"{d} → {b}",f"{e} → {f}",f"{c} → {a}"]
    if i%2:
        graph[-1] = f"{c} → {e}"
    r.shuffle(graph)
    spec=", ".join(graph)
    yield (f"An arrow means “imports”. Can these packages be built in dependency order? {spec}. Identify a cycle or give a valid build order.",
           f"Стрілка означає «імпортує». Чи можна зібрати пакети в порядку залежностей? {spec}. Вкажи цикл або наведи коректний порядок збирання.",
           f"Yes. Build in the order {f}, {e}, {c}, {b}, {a}, {d}, so each import is ready before its consumer." if i%2 else f"No. The cycle {a} → {b} → {c} → {a} blocks an ordering. Break at least one edge, for example by extracting the shared interface.",
           f"Так. Порядок {f}, {e}, {c}, {b}, {a}, {d} дає змогу зібрати кожну залежність раніше за її споживача." if i%2 else f"Ні. Цикл {a} → {b} → {c} → {a} унеможливлює такий порядок. Розірви принаймні один зв’язок, наприклад винеси спільний інтерфейс.")
    adj = {a:[b,c],b:[d],c:[d],d:[],e:[a],f:[]}
    changed = [b, c, d, a][i%4]
    rebuild={changed}
    for _ in adj:
        rebuild.update(k for k, dependencies in adj.items() if any(t in rebuild for t in dependencies))
    spec = " ".join(f"{k}({','.join(v)})" for k,v in sorted(adj.items()))
    order = ", ".join(sorted(rebuild))
    yield (f"Each package lists its direct dependencies in parentheses. {spec}. A change to {changed} triggers rebuilding it and every direct or indirect dependent. List the affected packages alphabetically.",
           f"У дужках наведено прямі залежності пакетів. {spec}. Зміна {changed} вимагає перезібрати цей пакет і всі пакети, які прямо чи опосередковано від нього залежать. Перелічи їх за абеткою.",
           f"{order}. Follow reverse dependencies starting at {changed} and visit each package once.",
           f"{order}. Від {changed} рухаємося до залежних пакетів і кожен враховуємо один раз.")
    keys = [f"{a}-{i+1}",f"{b}-{i+4}",f"{c}-{i+7}"]
    events = [(k, v) for k,v in zip(keys,(t,u,v))]
    seq = events + r.choices(events,k=3)
    r.shuffle(seq)
    yield (f"A consumer starts at zero. Each (event ID, increment) must be applied once per ID. It receives {seq}. What is the correct total, and how can a retry avoid double counting?",
           f"Лічильник спочатку дорівнює нулю. Кожну пару (ID події, приріст) треба врахувати лише раз за ID. Надійшло {seq}. Якою має бути сума і як уникнути повторного обліку?",
           f"{t+u+v} = {t} + {u} + {v}. Insert the event ID under a unique constraint and increment only on a successful insert, in the same transaction.",
           f"{t+u+v} = {t} + {u} + {v}. У межах однієї транзакції додай унікальний ID події та збільш лічильник лише тоді, коли вставлення вдалося.")
    delay = 50*r.randint(1,15)
    attempts = r.randint(3,6)
    cap = delay*r.randint(2,5)
    waits = [min(delay*2**j,cap) for j in range(attempts-1)]
    yield (f"The {a} client makes {attempts} attempts in total. The first is immediate. Each retry waits twice as long as the last, starting at {delay} ms and capped at {cap} ms. Ignore request duration. When does the final attempt start?",
           f"Клієнт {a} робить загалом {attempts} спроб. Перша — одразу. Перша пауза становить {delay} мс, далі час подвоюється до межі {cap} мс. Тривалість запитів не враховуй. Коли почнеться остання спроба?",
           f"After {sum(waits)} ms. There are {attempts-1} waits of {waits} ms.",
           f"Через {sum(waits)} мс. Тривалість пауз у мілісекундах — {waits}.")
    n,m = r.randint(4,14),r.randint(2,8)
    secs = 10+r.randrange(10)
    arrival = n*m+r.randint(-5,9)
    end = max(0,(arrival-n*m)*secs)
    yield (f"A queue starts empty. Arrivals are steady at {arrival} tasks/s, and {n} workers can each finish {m} tasks/s. In a continuous-flow estimate, how big is the backlog after {secs} seconds?",
           f"До порожньої черги рівномірно надходить {arrival} завдань за секунду. Кількість виконавців — {n}, кожен обробляє {m} завдань за секунду. Оціни розмір черги за {secs} с у моделі неперервного потоку.",
           f"{end} tasks. Capacity is {n*m} tasks/s. The backlog grows by max(0, {arrival} − {n*m}) tasks/s.",
           f"Залишок — {end}. Пропускна здатність становить {n*m} завдань за секунду. Щосекунди додається max(0, {arrival} − {n*m}) завдань.")
    timings = r.sample(range(12,520), 9+i%5)
    perc=[70,80,90,95][i%4]
    rank=(len(timings)*perc+99)//100
    result=sorted(timings)[rank-1]
    yield (f"Latencies in ms are {timings}. Compute p{perc} by nearest rank, using ceil(p × n) with p as a fraction and positions starting at one.",
           f"Затримки в мілісекундах — {timings}. Обчисли p{perc} методом найближчого рангу. Позиція дорівнює ceil(p × n), де p — частка, а відлік починається з одиниці.",
           f"{result} ms. Sort the samples and take position {rank} of {len(timings)}.",
           f"{result} мс. Після сортування беремо значення на позиції {rank} з {len(timings)}.")
    total = 100*r.randint(2,15)
    failure = r.randint(1,15)
    target = [97,98,99][i%3]
    limit = total*(100-target)//100
    yield (f"The {a} service needs at least {target}% success in a fixed batch of {total} requests. Exactly {failure} requests failed. Did the batch meet the goal? What is the failure budget?",
           f"Сервіс {a} має успішно обробити щонайменше {target}% із {total} запитів у пакеті. Невдалих запитів — {failure}. Чи досягнуто мети? Скільки помилок допускається?",
           ("Yes." if failure<=limit else "No.") + f" At most {limit} failures are allowed. The actual count is {failure}.",
           ("Так." if failure<=limit else "Ні.") + f" Допустима кількість помилок — {limit}, фактична — {failure}.")
    trace = [*r.choices([a,b,c,d],k=7),a,e,a]
    size = 2+i%3
    cache=[]; hits=0
    for key in trace:
        if key in cache:
            cache.remove(key);hits+=1
        elif len(cache)==size:
            cache.pop(0)
        cache.append(key)
    yield (f"An empty LRU cache holds {size} keys. Read {', '.join(trace)}, loading on misses. Count hits and give the final keys from least to most recently used.",
           f"Порожній LRU-кеш вміщує до {size} ключів. Послідовність читань — {', '.join(trace)}. Відсутні ключі додаються. Порахуй влучання і назви кінцеві ключі від найдовше невикористаного до останнього.",
           f"Hits: {hits}. Final order: {', '.join(cache)}. Each read moves its key to the newest position.",
           f"Влучань — {hits}. Порядок — {', '.join(cache)}. Після кожного читання переміщуємо ключ у кінець.")
    n = r.randint(3,12); m = r.randint(2,10); extra = i%3+1
    counts = [n,0 if i%2 else n+1,m,0 if i%3 else 2,extra]
    unmatched=counts.count(0)
    yield (f"Five {a} records have {counts} matching {b} rows, respectively. Join on their unique parent IDs. How many rows will an INNER JOIN and a LEFT JOIN from {a} each return?",
           f"Для п’яти записів {a} кількість відповідних рядків {b} становить {counts}. Об’єднуємо за унікальними ID батьківських записів. Скільки рядків повернуть INNER JOIN і LEFT JOIN від {a}?",
           f"INNER JOIN returns {sum(counts)}. LEFT JOIN returns {sum(counts)+unmatched}. Each unmatched parent contributes one extra row, giving {unmatched} extra overall.",
           f"INNER JOIN поверне {sum(counts)}. LEFT JOIN поверне {sum(counts)+unmatched}. Для кожного запису без відповідника залишається один рядок. Додаткових рядків — {unmatched}.")
    versions=[(i%6+1,n,z) for z in r.sample(range(1,35),3)] + [(i%6+1,n+1,m),(i%6+2,0,0)]
    r.shuffle(versions)
    fmt=lambda ver: ".".join(map(str,ver))
    result=fmt(max(ver for ver in versions if ver[:2]==(i%6+1,n)))
    view=", ".join(map(fmt,versions))
    yield (f"Keep major and minor versions fixed at {i%6+1}.{n}. Select the newest allowed patch from {view}. Compare components as integers.",
           f"Зафіксуй перші дві частини версії на {i%6+1}.{n}. Вибери найновіше допустиме виправлення з {view}. Компоненти порівнюй як цілі числа.",
           f"{result}. Filter by major and minor, then maximize the patch number.",
           f"{result}. Залишаємо версії зі збігом перших двох чисел і вибираємо найбільше третє число.")
    duration=r.randint(10,90)
    start=r.randint(2,22)
    instant = [start,start+duration,start+duration-1,start-1][i%4]
    valid=start<=instant<start+duration
    yield (f"A cache entry is written at t={start} s and expires after {duration} s. It is valid from insertion up to but excluding expiry. Can a read at t={instant} s use it?",
           f"Запис додали в кеш у момент t={start} с на {duration} с. Він чинний від моменту вставлення до моменту завершення строку, не включаючи його. Чи можна використати запис у момент t={instant} с?",
           ("Yes." if valid else "No.")+f" The valid interval is [{start}, {start+duration}) seconds.",
           ("Так." if valid else "Ні.")+f" Інтервал чинності — [{start}, {start+duration}) с.")
    major,minor = r.sample(range(1,30),2)
    yield (f"In release {major}.{minor}, clients still read a JSON field called {a}_count. We want to rename it {b}_count. Outline a compatible rollout and a regression test.",
           f"У версії {major}.{minor} клієнти ще читають поле JSON {a}_count. Треба перейменувати його на {b}_count. Запропонуй сумісний перехід і регресійний тест.",
           f"First check whether old clients tolerate extra fields. If so, emit both names from one value and migrate readers gradually. Otherwise version the response. Test that old clients read {a}_count and new clients read the same value from {b}_count. Retire the old field only after migration.",
           f"Спершу перевір, чи старі клієнти приймають додаткові поля. Якщо так, повертай одне значення під обома назвами й поступово онови читачів. Інакше запровадь нову версію відповіді. Перевір, що старий клієнт читає {a}_count, а новий отримує те саме значення з {b}_count. Вилучи старе поле після переходу.")
    key=r.choice(_WORDS)
    values=[r.randint(1,11),r.randint(12,29)]
    yield (f"The items endpoint orders rows only by timestamp. IDs {values[0]} and {values[1]} both have timestamp {i+30}. Pages contain one row. Which ordering and cursor prevent inconsistent ties when reading this fixed dataset?",
           f"Запит сортує записи лише за часом. ID {values[0]} і {values[1]} мають однакову позначку часу {i+30}. Розмір сторінки — один запис. Як задати порядок і курсор для однозначного перегляду цих незмінних даних?",
           f"Order by (timestamp, ID) ascending and use the full pair as the cursor. After ({i+30}, {values[0]}), request strictly greater pairs to get ({i+30}, {values[1]}).",
           f"Сортуй за парою (час, ID) за зростанням. Курсор має містити обидва значення. Після ({i+30}, {values[0]}) вибирай строго більші пари, щоб отримати ({i+30}, {values[1]}).")
    old=t*10; a1,b1=u,v
    yield (f"Two workers read the same counter value {old}. One adds {a1}, the other adds {b1}, and each writes its own computed value. The second worker writes last. What value remains and how can the lost update be prevented?",
           f"Два процеси зчитали те саме значення лічильника {old}. Один додав {a1}, інший — {b1}. Кожен записав обчислене значення, другий записав останнім. Що залишиться і як уникнути втрати оновлення?",
           f"The last write leaves {old+b1}. The intended value is {old+a1+b1}. Use an atomic increment or protect the complete read–modify–write sequence with one shared lock.",
           f"Залишиться {old+b1} замість {old+a1+b1}. Використай атомарне додавання або захисти весь цикл читання, зміни та запису спільним блокуванням.")
    data = [r.randrange(1,12) for _ in range(5)]
    many=sum(data)
    yield (f"The {key} report first fetches all five parent records, then fetches their children separately in five more queries. The counts are {data}. How many queries and child records does it read? Suggest a two-query design.",
           f"Звіт {key} завантажує п’ять батьківських записів одним запитом, а далі робить ще п’ять окремих запитів. Кількість дочірніх записів — {data}. Скільки запитів і дочірніх записів загалом? Як обійтися двома запитами?",
           f"Six queries read {many} children. Fetch the parents first, then fetch all children for the five IDs in one query and group by parent ID.",
           f"Шість запитів, дочірніх записів — {many}. Спочатку отримай батьківські записи, потім одним запитом вибери всі дочірні за п’ятьма ID та згрупуй їх за ID батьків.")


def _pc(r, i):
    """Desktop, spreadsheet, file organization and document workflows."""
    a,b,c,d,e = r.sample(_WORDS,5)
    suffix = r.choice([".csv",".txt",".pdf",".png",".ods"])
    year=2023+i%6
    files=[f"{a}_{n}{suffix}" for n in r.sample(range(1,80),4)]
    def number(name):
        return int(PurePosixPath(name).stem.split("_")[-1])
    ordered=sorted(files,key=number)
    renamed=", ".join(f"{a}_{number(fn):03d}{suffix}" for fn in ordered)
    yield (f"Suggest names so that these files sort numerically even in a simple alphabetical list. Use three digits. {', '.join(files)}.",
           f"Як назвати ці файли, щоб за абеткового сортування номери йшли за зростанням? Використай тризначні номери. {', '.join(files)}.",
           f"{renamed}. Pad each number on the left with zeros. Preview the new names before renaming.",
           f"{renamed}. Доповни номери зліва нулями й переглянь результат перед перейменуванням.")
    contents=[f"{w}{ext}" for w,ext in zip([a,b,c,d,e],[".pdf",".docx",".PDF",".pdf.bak",".png"])]
    r.shuffle(contents)
    yield (f"Which names have .pdf as their final extension, ignoring case? {', '.join(contents)}.",
           f"Які файли мають останнє розширення .pdf без урахування регістру? {', '.join(contents)}.",
           f"{a}.pdf and {c}.PDF. The final extension of {d}.pdf.bak is .bak. Show full extensions to check.",
           f"{a}.pdf і {c}.PDF. У {d}.pdf.bak останнє розширення — .bak. Для перевірки ввімкни показ розширень.")
    first=date(year,1+r.randint(0,8),r.randint(1,24))
    days=[first,first+timedelta(days=r.randint(7,22)),first+timedelta(days=r.randint(26,60))]
    display=days[:];r.shuffle(display)
    dates=", ".join(v.strftime("%d/%m/%Y") for v in display)
    answer=", ".join(f"{v.isoformat()}_{a}.pdf" for v in days)
    yield (f"I have invoices dated {dates} in DD/MM/YYYY format. Give filenames ending in _{a}.pdf that sort from oldest to newest.",
           f"Дати рахунків у форматі ДД/ММ/РРРР — {dates}. Запропонуй назви файлів із закінченням _{a}.pdf, які сортуватимуться від найдавнішого до найновішого.",
           f"{answer}. Put the four-digit year first, then month and day.",
           f"{answer}. На початку ставимо рік із чотирьох цифр, потім місяць і день.")
    start = r.randint(2,16)
    end = start+r.randint(4,27)
    export_name = f"{a}-{r.randint(1,4)}.pdf"
    extras=[end+2,end+4]
    spec=f"{start}-{end},{extras[0]},{extras[1]}"
    page_count=end-start+3
    yield (f"I want pages {start} through {end} plus {extras[0]} and {extras[1]} of {export_name}. The print dialog accepts comma-separated ranges. What should I enter and how many pages is that?",
           f"З {export_name} потрібні сторінки від {start} до {end} включно, а ще {extras[0]} та {extras[1]}. Вікно друку приймає діапазони через кому. Що ввести і скільки сторінок вийде?",
           f"Enter `{spec}`. That selects {end-start+1} consecutive pages plus two more, {page_count} in total.",
           f"Введи `{spec}`. У діапазоні {end-start+1} сторінок, ще дві окремо, разом {page_count}.")
    pages = r.randrange(11,101)
    copies = r.randint(2,8)
    yield (f"Print {copies} copies of a {pages}-page report on both sides, one page per side. Each copy starts on a new sheet. How many sheets do I need?",
           f"Потрібно надрукувати звіт на {pages} сторінок з обох боків аркуша, по сторінці на бік. Кількість копій — {copies}. Кожна копія починається на новому аркуші. Скільки аркушів потрібно?",
           f"{copies*((pages+1)//2)} sheets. Each copy needs {((pages+1)//2)} sheets, rounding up before multiplying by {copies}.",
           f"Потрібно {copies*((pages+1)//2)} аркушів. Для однієї копії округлюємо вгору до {((pages+1)//2)}, потім множимо на {copies}.")
    size = r.randint(8,50)
    nfiles=r.randint(9,75)
    mb=r.randint(1,4)*1024
    diff=mb-size*nfiles
    yield (f"A folder contains {nfiles} photos of {size} MiB each. The drive has {mb//1024} GiB free. Ignore filesystem overhead. Will the folder fit and by how much?",
           f"У теці {nfiles} фото по {size} МіБ. На диску вільно {mb//1024} ГіБ. Службові витрати ігноруй. Чи поміститься тека і яким буде залишок або дефіцит?",
           f"The folder needs {size*nfiles} MiB out of {mb} MiB. " + (f"Yes, {diff} MiB will remain." if diff>=0 else f"No, it is short by {-diff} MiB."),
           f"Тека потребує {size*nfiles} МіБ, доступно {mb} МіБ. " + (f"Так, залишиться {diff} МіБ." if diff>=0 else f"Ні, бракує {-diff} МіБ."))
    dims=r.choice([(4,3),(16,9),(3,2),(5,4),(2,3)])
    src=r.randint(120,310); dst=r.randrange(42,110)
    w,h = dims
    yield (f"Resize a {w*src} × {h*src} px photo to width {w*dst} px without stretching. Which height should I use, and how do I keep the original?",
           f"Зменшую фото {w*src} × {h*src} пікселів до ширини {w*dst} пікселів без розтягування. Яку висоту вказати і як зберегти оригінал?",
           f"Use {h*dst} px. Lock the aspect ratio at {w}∶{h} and export a copy under a different name.",
           f"Висота — {h*dst} пікселів. Зафіксуй пропорції {w}∶{h} та експортуй копію під іншою назвою.")
    col=r.choice("BCDEFGH");row=r.randint(2,10);last=15+(i*17)%32
    yield (f"Write the spreadsheet formula for the sum from cell {col}{row} to {col}{last}, inclusive. Use English function names. How many cells are included?",
           f"Напиши формулу електронної таблиці для суми від {col}{row} до {col}{last} включно. Використай англійську назву функції. Скільки клітинок у діапазоні?",
           f"`=SUM({col}{row}:{col}{last})` covers {last-row+1} cells.",
           f"`=SUM({col}{row}:{col}{last})` охоплює {last-row+1} клітинок.")
    constant=r.choice("JKL")
    yield (f"Multiply {col}{row} by the fixed conversion factor in {constant}1. Write a spreadsheet formula I can fill down, and show the formula at row {last}.",
           f"Помнож {col}{row} на сталий коефіцієнт із {constant}1. Напиши формулу для копіювання вниз і покажи її в рядку {last}.",
           f"Enter `={col}{row}*${constant}$1`. At row {last} it becomes `={col}{last}*${constant}$1`. Both dollar signs lock the factor cell.",
           f"Введи `={col}{row}*${constant}$1`. У рядку {last} отримаєш `={col}{last}*${constant}$1`. Обидва знаки долара фіксують адресу коефіцієнта.")
    values=[r.randrange(2,21) for _ in range(3)]
    table=[*values,0,None]; r.shuffle(table)
    labels=", ".join("—" if z is None else str(z) for z in table)
    yield (f"Cells {col}{row}:{col}{row+4} contain {labels}, with — denoting a truly blank cell. What does AVERAGE return? Explain the divisor.",
           f"У клітинках {col}{row}:{col}{row+4} записано {labels}. Риска означає порожню клітинку. Що поверне AVERAGE? Поясни, на яке число ділимо.",
           f"{sum(values)/4:g}. The blank is ignored and zero counts, so divide {sum(values)} by 4.",
           f"{f'{sum(values)/4:g}'.replace('.',',')}. Порожню клітинку пропускаємо, а нуль враховуємо. Ділимо {sum(values)} на 4.")
    state = r.choice(["paid","open","done","sent","ready","pending"])
    yield (f"Count exact matches for {state} in {col}{row}:{col}{last} in a spreadsheet. Use English function names and commas. Avoid matching longer text.",
           f"Порахуй у таблиці точні збіги зі словом {state} в діапазоні {col}{row}:{col}{last}. Використай англійську назву функції й кому. Довші фрази не підходять.",
           f'`=COUNTIF({col}{row}:{col}{last},"{state}")`. Omit wildcards. This comparison ignores case.',
           f'`=COUNTIF({col}{row}:{col}{last},"{state}")`. Не додавай символів підстановки. Регістр літер не враховується.')
    zip_code=f"00{r.randrange(100,990)}"
    yield (f"In {a}.csv, the customer code {zip_code} loses its first two zeros when opened in a spreadsheet. How do I import it unchanged?",
           f"Після відкриття {a}.csv у таблиці код клієнта {zip_code} втрачає перші два нулі. Як імпортувати його без змін?",
           f"Import the original CSV using the text import dialog. Set the code column type to Text before loading, then check that it reads {zip_code}.",
           f"Імпортуй вихідний CSV через діалог імпорту тексту. До завантаження вибери тип «Текст» для стовпця кодів і перевір, що бачиш {zip_code}.")
    picked = r.sample(_UA,3)
    sample = f"{picked[0]};{picked[1]};{i+3},5"
    yield (f"The first row of {b}.csv is `{sample}`. It uses UTF-8, Cyrillic text and decimal commas. Which import settings produce three columns and one numeric last field?",
           f"Перший рядок {b}.csv — `{sample}`. Файл у UTF-8, текст кирилицею, десятковий роздільник — кома. Як імпортувати три стовпці, щоб останнє поле було числовим?",
           f"Choose UTF-8, a semicolon as the field separator, and a decimal-comma locale. Preview three fields with {i+3},5 in the last one.",
           f"Вибери UTF-8, роздільник полів «крапка з комою» й локаль із десятковою комою. У попередньому перегляді мають бути три поля, в останньому — {i+3},5.")
    rev1,rev2=r.sample(range(1,95),2)
    yield (f"My desktop and laptop each edited {a}_{i+1}.odt offline, now labeled revisions {rev1} and {rev2}. Neither contains all changes. How do I resolve the conflict without losing edits?",
           f"На комп’ютері й ноутбуці окремо редагували {a}_{i+1}.odt без мережі. Версії {rev1} і {rev2} містять різні зміни. Як розв’язати конфлікт без втрат?",
           f"Keep separate copies of revisions {rev1} and {rev2}. Compare them in the document editor, merge edits into a third file and verify it on both devices before archiving either copy.",
           f"Збережи окремі копії версій {rev1} і {rev2}. Порівняй їх у редакторі, об’єднай зміни в третьому файлі та перевір його на обох пристроях. Лише після цього архівуй попередні версії.")
    area=f"A1:{col}{last}"
    yield (f"Range {area} contains a header in row 1, names in column A and dates in column {col}. How do I sort by newest date while keeping names attached?",
           f"У {area} перший рядок містить заголовки, стовпець A — імена, а {col} — дати. Як відсортувати за датою від найновішої та зберегти відповідність імен?",
           f"Select the full range {area}, mark row 1 as headers and sort by {col} descending. Check that the dates are stored as dates and that entire rows moved together.",
           f"Виділи весь діапазон {area}, познач перший рядок як заголовки й відсортуй за {col} за спаданням. Перевір, що значення розпізнано як дати й рядки перемістилися цілком.")
    naming = f"{a}-{i+1}"
    new=f"{b}-{i+2}"
    yield (f"Replace only the whole label {naming} in a document. Keep {naming}0 unchanged. The replacement should be {new}. What should I preview?",
           f"У документі заміни лише цілу позначку {naming} на {new}. Позначка {naming}0 має залишитися без змін. Що перевірити до заміни?",
           f"Search for the literal text {naming} with whole-word matching enabled. Preview all matches, confirm {naming}0 is excluded and replace the verified matches with {new}.",
           f"Знайди буквальний текст {naming} з пошуком лише цілих слів. Переглянь усі збіги, переконайся, що {naming}0 не виділено, і заміни перевірені збіги на {new}.")
    archive=[f"{v}_{i:02d}.txt" for v in [a,b,c,d]]
    got=archive[:];missing=got.pop(i%4);r.shuffle(got)
    yield (f"A backup should contain {', '.join(archive)}. A restore into an empty test folder shows {', '.join(got)}. What is missing and what else should I verify?",
           f"Резервна копія має містити {', '.join(archive)}. Після відновлення в порожню тестову теку є {', '.join(got)}. Чого бракує та що ще перевірити?",
           f"{missing} is missing. Check the backup inventory and restore log, then compare the other files with the originals by content or checksum. Keep the originals until a complete restore succeeds.",
           f"Бракує {missing}. Перевір перелік файлів копії та журнал відновлення. Звір вміст або контрольні суми інших файлів з оригіналами. Зберігай оригінали до успішного повного відновлення.")
    root=f"Projects/{a}"
    yield (f"An editor on Linux opened {root}/drafts/{b}.md. The image is at {root}/images/{c}.png. Give a relative Markdown link that still works if I move the entire {a} folder intact.",
           f"У редакторі Linux відкрито {root}/drafts/{b}.md. Зображення лежить у {root}/images/{c}.png. Дай відносне посилання Markdown, яке працюватиме після перенесення всієї теки {a} зі збереженням структури.",
           f"`[Image](../images/{c}.png)`. The two dots go up from drafts to {a}, then the path enters images.",
           f"`[Зображення](../images/{c}.png)`. Дві крапки ведуть із drafts до {a}, а далі шлях переходить до images.")


def _desktop(r,i):
    """Routine user operations in existing, trusted environments."""
    a,b,c,d = r.sample(_WORDS,4)
    name=f"{a} notes {i+3}.txt"
    start=f"/home/{b}/Documents/{c}"
    yield (f"On Ubuntu I am in {start}/drafts. How do I switch to the sibling folder named {d} files and show its absolute path in Bash?",
           f"В Ubuntu я в {start}/drafts. Як у Bash перейти до сусідньої теки з назвою {d} files і надрукувати її абсолютний шлях?",
           f"Run `cd '../{d} files' && pwd`. In a normal directory tree the path is `{start}/{d} files`. Quotes keep the space inside the name.",
           f"Виконай `cd '../{d} files' && pwd`. У звичайному дереві тек отримаєш `{start}/{d} files`. Лапки зберігають пробіл у назві.")
    n=r.randrange(3,26)
    program,desc,ukdesc=[("head","first","перші"),("tail","last","останні")][i%2]
    yield (f"In an Ubuntu terminal, display the {desc} {n} lines of the local file `{name}` without changing it. The file is in the current directory.",
           f"У терміналі Ubuntu покажи {ukdesc} {n} рядків локального файлу `{name}`, не змінюючи його. Файл лежить у поточній теці.",
           f"`{program} -n {n} '{name}'` prints up to {n} lines. The quotes keep the filename together.",
           f"`{program} -n {n} '{name}'` виведе щонайбільше {n} рядків. Лапки потрібні через пробіли в назві.")
    host = f"home-{d}"
    local = f"/home/{a}/Pictures/{b}"
    remote = f"/home/{c}/Documents/{a}"
    yield (f"My local Bash session is in {local}. I open an SSH session to my already configured personal computer {host}, change to {remote} there and run pwd. Then I type exit and run pwd again. What paths should I see?",
           f"Локальна оболонка Bash зараз у {local}. Через налаштоване з’єднання SSH я заходжу на власний комп’ютер {host}, переходжу там до {remote} і виконую pwd. Потім вводжу exit і знову pwd. Які шляхи побачу?",
           f"First `{remote}`, then `{local}`. The remote shell has its own working directory. Exiting returns you to the unchanged local shell.",
           f"Спершу `{remote}`, потім `{local}`. Віддалена оболонка має окрему робочу теку. Після виходу локальна тека залишиться тією самою.")
    target = f"{a}-{i+5}.pdf"
    folder = f"{d} files"
    yield (f"My personal Linux PC has a working SSH alias {host}. Its home folder contains `Documents/{target}`. On my laptop I am in an existing folder with a subfolder named `{folder}` and no file of that name there. How can I download just that file using scp?",
           f"Для власного ПК з Linux уже налаштовано SSH-псевдонім {host}. Файл `Documents/{target}` лежить відносно його домашньої теки. На ноутбуці в поточній теці є підтека `{folder}`, і такого файлу в ній немає. Як завантажити лише цей файл через scp?",
           f"Run `scp {host}:Documents/{target} './{folder}/'` on the laptop. The remote source comes first, followed by the quoted local destination.",
           f"На ноутбуці виконай `scp {host}:Documents/{target} './{folder}/'`. Спочатку вказано віддалене джерело, потім локальну теку в лапках.")
    seconds=r.randint(10,260)
    mbps = r.choice([8,16,24,32,40,48,64,80,96,120])
    mb=seconds*(mbps//8)
    yield (f"I am transferring a {mb} MB archive over my home network at a steady {mbps} Mbit/s. Use decimal units and ignore overhead. How many seconds should the transfer take?",
           f"Передаю архів розміром {mb} МБ у домашній мережі зі сталою швидкістю {mbps} Мбіт/с. Одиниці десяткові, службовими витратами знехтуй. Скільки секунд триватиме передавання?",
           f"{seconds} seconds. Divide {mbps} Mbit/s by 8 to get {mbps//8} MB/s, then divide {mb} MB by that rate.",
           f"{seconds} с. Ділимо {mbps} Мбіт/с на 8 і отримуємо {mbps//8} МБ/с. Ділимо {mb} МБ на цю швидкість.")
    if i%4==0:
        yield (f"In Firefox on Ubuntu I just closed the {a} project tab and then the {b} notes tab. How do I restore both, and which returns first?",
               f"У Firefox на Ubuntu я щойно закрив вкладку проєкту {a}, а потім вкладку нотаток {b}. Як відновити обидві та яка відкриється першою?",
               f"Press Ctrl+Shift+T twice. The most recently closed tab, {b}, returns first, followed by {a}.",
               f"Двічі натисни Ctrl+Shift+T. Першою повернеться остання закрита вкладка {b}, далі — {a}.")
    elif i%4==1:
        yield (f"Firefox on Ubuntu finished downloading {target}. I don't remember the destination folder. How can I locate the existing file?",
               f"Firefox на Ubuntu завершив завантаження {target}. Не пам’ятаю, куди саме. Як знайти вже завантажений файл?",
               f"Open the Downloads list from the Firefox menu. Find {target} and use the folder icon to open its containing folder.",
               f"Вибери «Завантаження» в меню Firefox. Знайди {target} і натисни значок теки, щоб перейти до файлу.")
    elif i%4==2:
        yield (f"A long web page in Firefox mentions {a}-{i} several times. I want the next occurrence on this page without searching the web. What should I do?",
               f"На довгій сторінці у Firefox кілька разів трапляється {a}-{i}. Як перейти до наступного збігу саме на цій сторінці, без вебпошуку?",
               f"Press Ctrl+F, enter `{a}-{i}` and press Enter to advance through the matches. Esc closes the find bar.",
               f"Натисни Ctrl+F, введи `{a}-{i}` і переходь до наступних збігів клавішею Enter. Esc закриває панель пошуку.")
    else:
        yield (f"In Firefox on Ubuntu I want the {c} project page saved in my bookmarks folder named {b}. I do not need an offline copy. What should I save?",
               f"У Firefox на Ubuntu хочу додати сторінку проєкту {c} у теку закладок {b}. Автономна копія не потрібна. Що зберегти?",
               f"Bookmark the page with Ctrl+D, choose the {b} folder and save. A bookmark stores the page address.",
               f"Натисни Ctrl+D, вибери теку {b} й збережи закладку. Вона міститиме адресу сторінки.")



def examples():
    """Yield (topic, language, prompt, response, group_id) in stable order."""
    for topic, generate in (("software-engineering", _swe), ("python", _python_tasks), ("practical-pc", _pc)):
        seen = set()
        for i in range(32):
            r = Random(f"{topic}{i}")
            items = list(generate(r, i))
            if topic == "practical-pc":
                items.extend(_desktop(r, i))
            for j, (en, uk, answer, translation) in enumerate(items):
                group = f"desk26-{topic}-{j:02d}-{i:02d}"
                for language, prompt, reply in (("en", en, answer), ("uk", uk, translation)):
                    if prompt in seen or not prompt.strip() or not reply.strip():
                        raise ValueError(f"duplicate or empty text in {group}: {prompt}")
                    seen.add(prompt)
                    yield topic, language, prompt, reply, group
