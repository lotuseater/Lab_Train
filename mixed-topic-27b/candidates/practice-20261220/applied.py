"""Matched exercises on synthetic records. No calls to external tools."""
from fractions import Fraction
import json
from random import Random


def _item(topic, family, index, variant, lang, prompt, response):
    return dict(topic=topic, family=family, group=f"{family}-{index:02d}",
                variant=variant, lang=lang, prompt=prompt, response=response)


def _winner(a, b, uk):
    if a == b:
        return "Однаково." if uk else "Tie."
    return "A." if a > b else "B."


def _rates(i):
    # Raw counts stay fixed while the rate ranking changes in both directions.
    x = 3 + i % 6
    y = x + 2 + i // 6
    scale = 4 + i % 5
    for shift, label in enumerate(("below", "equal", "above", "incomplete"), -1):
        m, n = x * scale + shift, y * scale - shift
        if label == "incomplete":
            m, n = (None, n) if i % 4 < 2 else (m, None)
        a, b = ((x, m), (y, n)) if i % 2 else ((y, n), (x, m))
        table = f"A | {a[0]} | {a[1] or '?'}\nB | {b[0]} | {b[1] or '?'}"
        for lang in ("en", "uk"):
            uk = lang == "uk"
            question = (
                "У таблиці вказано цех, кількість бракованих виробів і загальну кількість перевірених виробів. "
                "Де частка браку більша? Якщо частки рівні або даних бракує, вкажи це. Обґрунтуй відповідь."
                if uk else
                "The columns give the workshop, defective units and total units inspected. "
                "Which workshop had the higher defect rate? Say if the rates tie or information is missing. Explain."
            )
            if m is None or n is None:
                site = "A" if a[1] is None else "B"
                answer = (f"Бракує даних. Для цеху {site} невідомо, скільки виробів перевірили. "
                          "Залежно від цієї кількості частка може бути як більшою, так і меншою, ніж в іншому цеху."
                          if uk else
                          f"Insufficient data. The total inspected at {site} is missing. "
                          "Depending on that total, its rate could be above or below the other workshop’s rate.")
            else:
                left, right = Fraction(*a), Fraction(*b)
                op = ">" if left > right else "<" if left < right else "="
                answer = f"{_winner(left, right, uk)} {a[0]}/{a[1]} {op} {b[0]}/{b[1]}."
            yield _item("analysis", "defect-rates", i, label, lang, question + "\n" + table, answer)


def _accuracy(i):
    # Different task sizes. Cross the weighting rule with a change in model B's predictions.
    small, factor = 10 + 2 * (i % 6), 2 + i // 6
    large = small * factor
    gain = 2 + i % 2
    base = small // 2
    for setting, loss in [("cross", gain + 1), ("control", (gain, factor * gain, 1)[i % 3])]:
        first = (small, base + gain, base)
        second = (large, large // 2, large // 2 + loss)
        tasks = [first, second] if i % 4 < 2 else [second, first]
        if i % 2:
            tasks = [(n, b, a) for n, a, b in tasks]
        (n, a, b), (m, c, d) = tasks
        table = f"X | {n} | {a} | {b}\nY | {m} | {c} | {d}"
        for weight in ("item", "task"):
            def score(x, y):
                if weight == "item":
                    return f"({x} + {y})/{n+m}", Fraction(x+y, n+m)
                return f"({x}/{n} + {y}/{m})/2", (Fraction(x, n) + Fraction(y, m)) / 2

            left, u = score(a, c)
            right, v = score(b, d)
            for lang in ("en", "uk"):
                uk = lang == "uk"
                if uk:
                    rule = "кожен приклад" if weight == "item" else "кожна з двох задач"
                    prompt = ("Дві моделі пройшли однакову перевірку на двох неперетинних наборах. "
                              "Стовпці містять назву задачі, кількість прикладів та кількість правильних "
                              f"відповідей моделей A і B відповідно. Однакову вагу має {rule}. "
                              "Обчисли частку правильних відповідей для кожної моделі за цим правилом. "
                              "У якої моделі цей показник вищий? Якщо він однаковий, зазнач це.")
                else:
                    rule = "each example" if weight == "item" else "each task"
                    prompt = ("Two models took the same test on disjoint sets. Columns give the task, number "
                              f"of examples, correct predictions by A and correct predictions by B. Give {rule} "
                              "equal weight. Compute both accuracies and name the winner or report a tie.")
                answer = f"A = {left} = {u}. B = {right} = {v}. {_winner(u, v, uk)}"
                yield _item("machine-learning", "accuracy-weights", i, f"{setting}-{weight}",
                            lang, prompt + "\n" + table, answer)


def _clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _windows(i):
    start = 480 + i * 13
    short = 18 + i
    long = short + 7 + i % 5
    later = start + short + 5 + i % 7
    slots = ((start, start + short), (later, later + long))
    times = ", ".join(f"{_clock(a)}–{_clock(b)}" for a, b in slots)
    for k, length in enumerate((short-1, short, short+1, long, long+1)):
        begin = next((a for a, b in slots if b-a >= length), None)
        for lang in ("en", "uk"):
            uk = lang == "uk"
            prompt = (f"Зала вільна сьогодні лише в такі проміжки часу — {times}. "
                      f"Коли найраніше можна провести зустріч тривалістю {length} хв без перерви? "
                      "Можна завершити зустріч точно на межі проміжку. Вкажи початок і кінець або поясни, чому часу бракує."
                      if uk else
                      f"The room is available today only during {times}. When is the earliest uninterrupted "
                      f"{length}-minute meeting? Finishing exactly at a boundary is allowed. "
                      "Give the start and end or explain why no slot works.")
            if begin is not None:
                answer = f"{_clock(begin)}–{_clock(begin+length)}."
            else:
                answer = (f"Часу бракує. Найдовший проміжок триває {long} хв, а потрібно {length} хв."
                          if uk else f"No slot fits. The longest window is {long} minutes and the meeting needs {length}.")
            yield _item("planning", "meeting-windows", i, f"duration-{k}", lang, prompt, answer)


def _revisions(i):
    # Hold the claim and numbers fixed. A signature is valid for its own collection only.
    key, other = f"K{102+i}", f"K{160-i}"
    old, new = 18 + i, 65 - i
    if i % 2:
        old, new = new, old
    claim = old if i % 4 < 2 else new
    order = Random(872+i).sample(range(3), 3)
    for earlier, later in ((True, True), (False, True), (True, False), (False, False)):
        docs = [(key, 2, old, earlier), (key, 3, new, later), (other, 4, old+1, True)]
        current = (3, new) if later else (2, old) if earlier else None
        variant = f"s{int(earlier)}{int(later)}"
        for lang in ("en", "uk"):
            uk = lang == "uk"
            signed, draft = ("підписано", "чернетка") if uk else ("signed", "draft")
            table = "\n".join(f"{k} | {rev} | {count} | {signed if ok else draft}"
                              for k, rev, count, ok in (docs[j] for j in order))
            brief = ("Опис фондів. У рядку вказано код фонду, номер версії, кількість мап і статус. "
                     "Для кожного фонду чинною є підписана версія з найбільшим номером."
                     if uk else "Inventory. Each row gives collection, revision, map count and status. "
                     "For each collection, only the highest numbered signed revision is authoritative.")
            ask = (f"Скільки мап у фонді {key}? Напиши лише число або «?» за відсутності підписаних даних."
                   if uk else f"How many maps are in {key}? Give only the number or ? if there is no signed record.")
            context = brief + "\n" + table + "\n"
            yield _item("recall", "inventory-revisions", i, variant+"-count", lang, context + ask,
                        str(current[1]) if current else "?")
            if lang == "en":
                check = (f"An editor claims {key} has {claim} maps. Is that supported, contradicted or unresolved? "
                         "Identify the governing record if available.")
                if current:
                    result = "Supported" if current[1] == claim else "Contradicted"
                    answer = f"{result}. Signed revision {current[0]} for {key} lists {current[1]} maps."
                else:
                    answer = f"Unresolved. Neither revision for {key} is signed."
                yield _item("english-evidence", "inventory-revisions", i, variant+"-claim", lang, context + check, answer)


def _arguments(i):
    fields = ("room", "start", "minutes")
    room = f"R{110+i}"
    start = _clock(480 + i * 7)
    duration = 15 + i
    # The same update can leave different gaps depending on the original record.
    a, b, c = fields[i % 3], fields[(i+1) % 3], fields[(i+2) % 3]
    for k in range(4):
        prior = dict(room=room, start=start, minutes=duration)
        update = {c: prior[c]}
        prior[c] = None
        if k & 1:
            prior[a] = None
        if k & 2:
            update[b] = None
        missing = ({a} if k & 1 else set()) | ({b} if k & 2 else set())
        fixture = json.dumps([prior, update], separators=(",", ":"))
        answer = json.dumps([field for field in fields if field in missing])
        for lang in ("en", "uk"):
            prompt = ("Для умовного пошуку вільної зали потрібні поля room, start, minutes. "
                      "Другий об’єкт оновлює перший. Пропущені поля залишаються без змін, null вилучає значення. "
                      "Поверни лише масив JSON із назвами полів, які ще треба уточнити, у вказаному порядку. "
                      "Якщо всі дані відомі, поверни []." if lang == "uk" else
                      "A mock room search requires room, start, minutes. The second object updates the first. "
                      "Omitted fields stay unchanged and null clears a value. Return only a JSON array of fields "
                      "still needed in the listed order. Return [] when complete.")
            yield _item("tool-use", "revised-arguments", i, f"edit-{k}", lang, prompt + "\n" + fixture, answer)


def rows():
    for i in range(24):
        for make in (_rates, _accuracy, _windows, _revisions, _arguments):
            yield from make(i)
