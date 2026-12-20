"""Original desktop exercises. Both workspaces and sheets are fictional."""

from itertools import product
from random import Random


def _pair(family, key, variant, questions, answer, reasons):
    for lang, prompt, why in zip(("en", "uk"), questions, reasons, strict=True):
        yield dict(topic="practical-pc", family=family, group=f"{family}-{key}",
                   variant=variant, lang=lang, prompt=prompt, response=f"`{answer}` {why}")


def _files(key, word, rng):
    root = f"/work/{word}"
    names = [word + ".png", word.title() + ".png"]
    editions = [f"v{k}" for k in rng.sample(range(1, 50), 2)]
    sizes = rng.sample(range(100, 900), 4)
    files = {(v, name): size for (v, name), size in zip(product(editions, names), sizes)}
    table = ", ".join(f"`{v}/{name}` ({size})" for (v, name), size in files.items())
    for (v, name), size in files.items():
        link = f"../archive/{v}/scans"
        request = f"current/../{name}"
        caps = name[0].isupper()
        questions = (
            f"Linux, case-sensitive. Under `{root}/archive` the files and sizes in KiB are {table}. "
            f"In `{root}/desk`, `current` is a symbolic link to the existing folder `{link}`. "
            f"An editor opens `{request}` from desk (first letter of the filename in {'upper' if caps else 'lower'}case). "
            "Follow links before processing .. and give the physical path and size.",
            f"У Linux регістр важливий. У теці `{root}/archive` є такі файли з розмірами в КіБ у дужках — {table}. "
            f"У теці `{root}/desk` символічне посилання `current` веде до наявної теки `{link}`. "
            f"Редактор відкриває з desk файл `{request}` (назва починається з {'великої' if caps else 'малої'} літери). "
            "Спершу перейди за посиланням, потім оброби .. і вкажи фізичний шлях та розмір.",
        )
        reasons = (f"{size} KiB. From scans, .. takes us to {v}. Match the exact case of `{name}`.",
                   f"{size} КіБ. Із теки scans крок .. веде до {v}. Звіряємо регістр літер у `{name}`.")
        yield from _pair("physical-path", key, v + ("-upper" if caps else "-lower"),
                         questions, f"{root}/archive/{v}/{name}", reasons)


def _sheet(key, rng):
    col, row = rng.choice("CDEFGH"), key + 5
    dx, dy = rng.choice((-2, -1, 1, 2)), rng.choice((-3, -2, 1, 4))
    src, dst = f"K{row+2}", f"{chr(ord('K')+dx)}{row+2+dy}"
    for lock_col, lock_row in product((False, True), repeat=2):
        c, r = "$" if lock_col else "", "$" if lock_row else ""
        expr = f"={c}{col}{r}{row}*2"
        target = f"={c}{col if lock_col else chr(ord(col)+dx)}{r}{row if lock_row else row+dy}*2"
        questions = (
            f"A spreadsheet has `{expr}` in {src}. I copy that cell and paste its formula into {dst}. "
            "What formula appears there? Explain each coordinate.",
            f"У клітинці {src} електронної таблиці записано `{expr}`. Я копіюю клітинку і вставляю формулу в {dst}. "
            "Яка формула з’явиться там? Поясни зміну кожної координати.",
        )
        reasons = (("The column stays fixed." if c else f"The column shifts by {dx:+d}.") + " " +
                   ("The row stays fixed." if r else f"The row shifts by {dy:+d}."),
                   ("Стовпець зафіксовано." if c else f"Зсув стовпця становить {dx:+d}.") + " " +
                   ("Рядок зафіксовано." if r else f"Зсув рядка становить {dy:+d}."))
        yield from _pair("formula-copy", key, f"lock-{int(lock_col)}{int(lock_row)}",
                         questions, target, reasons)


def rows():
    rng = Random(12202026)
    for i, word in enumerate("map iris chess bee ridge note pine gate cloud fern tile view".split()):
        yield from _files(i, word, rng)
        yield from _sheet(i, rng)
