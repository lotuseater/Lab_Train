"""Original paired programming exercises. No code is executed during generation."""

from itertools import accumulate, product
from random import Random


def _pair(topic, family, key, variant, code, questions, output, reasons, patch=None):
    fence = "sql" if topic == "software-engineering" else topic
    for lang, question, reason in zip(("en", "uk"), questions, reasons, strict=True):
        prompt = f"{question}\n\n```{fence}\n{code}\n```"
        response = f"`{output}` {reason}"
        if patch:
            response = f"```{fence}\n{patch}\n```\n" + response
        yield dict(topic=topic, family=family, group=f"{family}-{key}", variant=variant,
                   lang=lang, prompt=prompt, response=response)


def _cpp(body, headers=()):
    includes = "".join(f"#include <{h}>\n" for h in ("iostream", *headers))
    return includes + "int main() {\n    " + body.replace("\n", "\n    ") + "\n}"


def _division():
    # Keep the four sign choices and both runtimes together, including exact controls.
    magnitudes = [(1, 8), (3, 5), (7, 2), (9, 4), (13, 3), (17, 6),
                  (19, 7), (21, 21), (92, 23), (111, 37), (428, 9), (507, 11)]
    for x, y in magnitudes:
        for sa, sb in product((1, -1), repeat=2):
            a, b = sa*x, sb*y
            sign = ("p" if sa > 0 else "n") + ("p" if sb > 0 else "n")
            for topic, runtime in (("cpp", "C++20"), ("python", "Python 3")):
                if topic == "cpp":
                    q = sa*sb*(x//y)
                    code = _cpp(f"int a = {a}, b = {b};\nstd::cout << a / b << ' ' << a % b;")
                    reasons = ("Integer division truncates toward zero.",
                               "Цілочисельне ділення відкидає дробову частину в напрямку до нуля.")
                else:
                    q = a // b
                    code = f"a, b = {a}, {b}\nprint(a // b, a % b)"
                    reasons = ("`//` rounds the quotient down.",
                               "Оператор `//` округлює частку донизу.")
                r = a - q*b
                questions = (f"What does this {runtime} program print? Explain the quotient and check the remainder.",
                             f"Що виведе ця програма мовою {runtime}? Поясни, як отримано частку, і перевір остачу.")
                identity = f" {a} = ({q}) × ({b}) + ({r})."
                yield from _pair(topic, "signed-division", f"{x}-{y}", f"{topic}-{sign}",
                                 code, questions, f"{q} {r}", [s + identity for s in reasons])


def _closures(key, initial, u, v, w):
    for shared in (False, True):
        second = initial + v + (u if shared else 0)
        third = initial + u + w + (v if shared else 0)
        output = f"{initial+u} {second} {third}"
        capture = "&n" if shared else "n"
        cpp = _cpp(f"""int n = {initial};
auto step = [{capture}](int d) mutable {{ return n += d; }};
auto other = step;
int a = step({u});
int b = other({v});
int c = step({w});
std::cout << a << ' ' << b << ' ' << c;""")
        py = f"""def make(n):
    def step(d):
        nonlocal n
        n += d
        return n
    return step

step = make({initial})
other = {"step" if shared else f"make({initial})"}
print(step({u}), other({v}), step({w}))"""
        for topic, runtime, code, reason in (
            ("cpp", "C++20", cpp, (
                ("Both copies refer to the same outer `n`.", "Обидві копії посилаються на ту саму зовнішню змінну `n`."),
                ("Each copy has its own captured value of `n`.", "Лямбда захоплює `n` за значенням, тож кожна копія змінює власну змінну."),
            )),
            ("python", "Python 3", py, (
                ("Both names refer to one closure and share `n`.", "Обидві назви вказують на одне замикання зі спільною змінною `n`."),
                ("Each call to `make` creates a separate `n`.", "Кожен виклик `make` створює окрему змінну `n`."),
            )),
        ):
            questions = (f"Predict the three numbers printed in {runtime}. Why does the second call affect or leave unchanged the state read by the third?",
                         f"Які три числа виведе програма мовою {runtime}? Чи змінює другий виклик стан, який бачить третій, і чому?")
            state = second if shared else initial+u
            en, uk = reason[0 if shared else 1]
            reasons = (f"{en} The last call starts at {state} and adds {w}.",
                       f"{uk} Останній виклик починає з {state} і додає {w}.")
            variant = topic + ("-shared" if shared else "-separate")
            yield from _pair(topic, "closure-state", key, variant, code, questions, output, reasons)


def _balances(key, seed, delta):
    balances = list(accumulate(delta, initial=seed))
    cpp = _cpp(f"""int seed = {seed};
std::vector<int> delta{{{', '.join(map(str, delta))}}}, out(delta.size());
MISSING
for (auto n : out) std::cout << n << ' ';""", ("vector", "numeric", "functional"))
    py = f"""from itertools import accumulate
seed = {seed}
delta = {delta}
MISSING
print(*out)"""
    for after in (False, True):
        trace = balances[1:] if after else balances[:-1]
        en, uk = ("after", "після") if after else ("before", "до")
        stem = "delta.begin(), delta.end(), out.begin(), "
        cpp_patch = (f"std::inclusive_scan({stem}std::plus<int>{{}}, seed);" if after
                     else f"std::exclusive_scan({stem}seed);")
        py_patch = "out = list(accumulate(delta, initial=seed))" + ("[1:]" if after else "[:-1]")
        for topic, code, operation, patch in (
            ("cpp", cpp, "C++20 (`std::inclusive_scan` / `std::exclusive_scan`)", cpp_patch),
            ("python", py, "Python 3.11 (`accumulate`)", py_patch),
        ):
            questions = (
                f"{operation}. Replace `MISSING` with one line so `out` contains the balance just {en} each change in `delta`, starting from `seed`. Give the line and the printed numbers.",
                f"{operation}. Заміни `MISSING` одним рядком, щоб `out` містив баланс безпосередньо {uk} кожної зміни з `delta`. Початковий баланс — `seed`. Наведи рядок і числа, які виведе програма.",
            )
            reasons = ((f"The first balance includes the first change, giving {seed} + ({delta[0]}) = {trace[0]}.",
                        f"Перший баланс уже враховує першу зміну, тому {seed} + ({delta[0]}) = {trace[0]}.")
                       if after else
                       (f"The first balance is {seed}. The final change is still pending at the last output position.",
                        f"Перший баланс дорівнює {seed}. Останній елемент ще не враховує останньої зміни."))
            yield from _pair(topic, "balance-scan", key, f"{topic}-{en}", code, questions,
                             " ".join(map(str, trace)), reasons, patch)


def _joins(key, rng):
    # Rotate the order of an unmatched parent, one with only inactive children,
    # and two with active children. Some active scores are NULL.
    ids = rng.sample(range(10, 99), 4)
    items = [(ids[1], 0, 7), (ids[2], 1, None), (ids[2], 0, 3)]
    items.extend((ids[3], 1, rng.randrange(10)) for _ in range(rng.randint(1, 4)))
    items.extend((ids[2], 1, rng.randrange(10)) for _ in range(rng.randrange(3)))
    rng.shuffle(items)
    parents = ", ".join(f"({pid})" for pid in sorted(ids))
    children = ", ".join(f"({pid}, {live}, {score if score is not None else 'NULL'})"
                         for pid, live, score in items)
    for on, star in product((True, False), repeat=2):
        clause = "AND" if on else "WHERE"
        count = "*" if star else "c.score"
        sql = f"""WITH p(id) AS (VALUES {parents}),
     c(pid, live, score) AS (VALUES {children})
SELECT p.id, COUNT({count})
FROM p LEFT JOIN c ON p.id = c.pid
{clause} c.live = 1
GROUP BY p.id ORDER BY p.id;"""
        result = []
        for pid in sorted(ids):
            scores = [s for k, live, s in items if k == pid and live]
            if not scores and not on:
                continue
            n = max(1, len(scores)) if star else sum(s is not None for s in scores)
            result.append(f"({pid}, {n})")
        questions = ("In SQLite, list the result rows in order and explain how filtering and NULL affect the counts.",
                     "Наведи рядки результату в порядку, у якому їх поверне SQLite. Як умова відбору та NULL впливають на підрахунок?")
        keep = (("The ON filter keeps every parent. When no live child matches, its columns are NULL.",
                 "З умовою в ON залишаються всі батьківські записи. За відсутності активного збігу поля таблиці c мають значення NULL.")
                if on else
                ("The WHERE filter drops parents with no live match.",
                 "Умова в WHERE вилучає батьківські записи без активного відповідника."))
        rule = (("COUNT(*) counts every remaining row.", "COUNT(*) враховує кожен рядок результату з’єднання після відбору.")
                if star else
                ("COUNT(c.score) skips NULL scores.", "COUNT(c.score) пропускає значення NULL."))
        variant = ("on" if on else "where") + ("-rows" if star else "-scores")
        yield from _pair("software-engineering", "sql-null", key, variant, sql, questions,
                         ", ".join(result), [a + " " + b for a, b in zip(keep, rule)])


def _run_heads(key, rng):
    """Sorted input. Keep the last run separate from the last single item."""
    a, b, c, d = sorted(rng.sample(range(-20, 30), 4))
    prefix = [a] * rng.randint(1, 3) + [b] * rng.randint(1, 3) + [c] * rng.randint(1, 3)
    for repeat in (False, True):
        values = prefix + [c if repeat else d]
        code = _cpp(f"""std::vector<int> v{{{', '.join(map(str, values))}}};
std::size_t i = 0;
while (i + 1 < v.size()) {{
    std::size_t j = i + 1;
    while (MISSING) ++j;
    std::cout << v[i] << ' ';
    i = j;
}}
if (i < v.size()) std::cout << v[i];""", ("vector", "cstddef"))
        questions = (
            "C++20. Fill `MISSING` with two tests joined by && to print each distinct value of any sorted vector once. Give the numbers printed here. On this input, would reversing the two tests cause an out-of-bounds read?",
            "C++20. Заміни `MISSING` двома перевірками, з’єднаними через &&, щоб вивести кожне значення довільного відсортованого вектора один раз. Які числа виведе програма? Чи вийде вона за межі вектора на цьому вході, якщо поміняти перевірки місцями?",
        )
        reasons = ((f"Yes. The final run reaches j = {len(values)}. Check the bound first so && skips the invalid read.",
                    f"Так. На останній серії j досягає {len(values)}. Спершу перевіряємо межу, тоді && пропускає недопустиме читання.")
                   if repeat else
                   ("No. The final value occurs only once and the last if handles it. Still check the bound first for inputs ending in a repeated value.",
                    "Ні. Останнє значення трапляється лише раз, його обробляє останній if. Для входів із повтором наприкінці спочатку треба перевіряти межу."))
        variant = "repeated" if repeat else "single"
        yield from _pair("cpp", "run-heads", key, variant, code, questions,
                         " ".join(map(str, sorted(set(values)))), reasons,
                         "j < v.size() && v[j] == v[i]")


def rows():
    yield from _division()
    rng = Random(20261220)
    for key in range(16):
        changes = rng.sample([x for x in range(-13, 14) if x], 3)
        yield from _closures(key, key - 7, *changes)
        delta = [rng.choice((-2, 4, -8, 3))] + rng.sample(range(-9, 10), 3 + key % 4)
        yield from _balances(key, 6*key - 30, delta)
        yield from _joins(key, rng)
    for key in range(16):
        yield from _run_heads(key, rng)
