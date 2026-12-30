"""Paired bilingual causal state supervision beyond numeric counts."""
import argparse
import gzip
import hashlib
import itertools
import json
import random
from pathlib import Path

DOMAINS = ("places", "lamps", "order")
LANG = ("en", "uk")
ENTITIES = {
    "train": {"en": ("Marta", "Nora", "Oksana", "Ada", "Lada"),
              "uk": ("Марта", "Нора", "Оксана", "Ада", "Лада")},
    "held": {"en": ("Iva", "Mira", "Rada", "Tina", "Daria"),
             "uk": ("Іва", "Міра", "Рада", "Тіна", "Дарія")},
}
ROOMS = {
    "train": {"en": ("Atrium", "Studio", "Gallery"), "uk": ("Атріум", "Студія", "Галерея")},
    "held": {"en": ("Lobby", "Archive", "Lounge"), "uk": ("Вестибюль", "Архів", "Вітальня")},
}
LAMPS = {"en": ("off", "on"), "uk": ("вимкнено", "увімкнено")}
START = {
    ("places", "train"): ("At opening, the volunteers are stationed as follows: {entries}.",
                          "На початку зміни волонтери на таких постах: {entries}."),
    ("places", "held"): ("The rehearsal team starts in three rooms: {entries}.",
                         "Репетиційна група починає в трьох кімнатах: {entries}."),
    ("lamps", "train"): ("The workshop lamps start in these states: {entries}.",
                         "Початковий стан ламп у майстерні: {entries}."),
    ("lamps", "held"): ("Before the exhibition opens, the display lights are set up as follows: {entries}.",
                        "Перед відкриттям виставки світильники мають такі стани: {entries}."),
    ("order", "train"): ("At the library desk, the people waiting are, from first to last: {entries}.",
                         "Біля стійки бібліотеки черга від першої до останньої людини така: {entries}."),
    ("order", "held"): ("The shuttle boarding list, in boarding order, reads: {entries}.",
                        "У списку на посадку в автобус імена йдуть у такому порядку: {entries}."),
}
EDIT = {
    ("places", "train"): ("{a} and {b} swap rooms.", "{a} і {b} міняються кімнатами."),
    ("places", "held"): ("At the next cue, {a} trades rooms with {b}.", "За наступним сигналом {a} і {b} обмінюються кімнатами."),
    ("lamps", "train"): ("The caretaker presses the switches for {a} and {b} once each.",
                         "Доглядач по разу натискає вимикачі ламп «{a}» і «{b}»."),
    ("lamps", "held"): ("A technician reverses the setting of each light labeled {a} or {b}.",
                        "Технік змінює стан кожного зі світильників «{a}» і «{b}» на протилежний."),
    ("order", "train"): ("{a} and {b} trade places in the line.", "{a} і {b} міняються місцями в черзі."),
    ("order", "held"): ("The driver exchanges the boarding positions of {a} and {b}.",
                        "Водій міняє місцями два імені у списку: «{a}» та «{b}»."),
}
IDLE = {
    ("places", "train"): ("A bell rings; everyone stays put.", "Лунає дзвінок; усі лишаються на місцях."),
    ("places", "held"): ("There is a brief pause; nobody moves.", "Під час короткої паузи ніхто не переходить в іншу кімнату."),
    ("lamps", "train"): ("Someone wipes the switch panel without pressing a button.",
                         "Панель протирають, не натискаючи кнопок."),
    ("lamps", "held"): ("The exhibition guide checks the labels; the lighting stays as it was.",
                        "Екскурсовод перевіряє таблички, а освітлення не змінюється."),
    ("order", "train"): ("The librarian calls for quiet and the line keeps its order.",
                         "Бібліотекар просить тиші; порядок у черзі не змінюється."),
    ("order", "held"): ("The shuttle is delayed; the boarding list stays as it is.",
                        "Автобус затримується, але список на посадку лишається без змін."),
}
RESET = {
    "places": ("Everyone returns to their opening room.", "Усі повертаються до своїх початкових кімнат."),
    "lamps": ("The lamps are put back to their opening settings.", "Лампам повертають їхні початкові налаштування."),
    "order": ("The organizer restores the original order.", "Організатор відновлює початковий порядок."),
}
QUESTIONS = {
    "places": (("Which room is {a} in now?", "Which room is {b} in now?"),
               ("У якій кімнаті зараз {a}?", "У якій кімнаті зараз {b}?")),
    "lamps": (("Which lights are on now?", "Is the light labeled {a} on now?"),
              ("Які лампи зараз увімкнено?", "Чи увімкнено зараз лампу «{a}»?")),
    "order": (("Who is first now?", "Who is last now?"),
              ("Хто зараз перший у списку?", "Хто зараз останній у списку?")),
}
SEEDS = {"train": 108601, "held": 108651}
PER_CELL = {"train": 40, "held": 16}
PAIRS = tuple(itertools.combinations(range(3), 2))


def fingerprint(domain, initial, events):
    candidates = []
    for perm in itertools.permutations(range(3)):
        values = tuple(initial[perm.index(i)] for i in range(3))
        canonical = tuple((op, tuple(sorted(perm[i] for i in pair))) for op, pair in events if op != "idle")
        candidates.append((values, canonical))
    return domain, min(candidates)


def worlds(split, seen):
    rng = random.Random(SEEDS[split])
    grid = list(itertools.product(DOMAINS, ("short", "long"), ("persistent", "reset"), range(PER_CELL[split])))
    rng.shuffle(grid)
    for index, (domain, length_band, condition, _) in enumerate(grid):
        while True:
            length = rng.choice(range(7, 13) if length_band == "short" else range(16, 25))
            initial = rng.sample(range(3), 3) if domain != "lamps" else [rng.randrange(2) for _ in range(3)]
            changed = rng.randrange(2, length - 3)
            reset = rng.randrange(changed + 1, length - 1)
            idle = rng.choice([i for i in range(1, length) if i not in (changed, reset)])
            events = [("apply", rng.choice(PAIRS)) for _ in range(length - 1)]
            events[idle - 1] = ("idle", ())
            if condition == "reset":
                events[reset - 1] = ("restore", ())
            twin = events.copy()
            twin[changed - 1] = ("apply", rng.choice([p for p in PAIRS if p != events[changed-1][1]]))
            keys = {fingerprint(domain, initial, branch) for branch in (events, twin)}
            if len(keys) == 2 and not keys.intersection(seen):
                seen.update(keys)
                break
        labels = rng.sample(range(5), 3)
        yield index, domain, length_band, condition, initial, events, twin, changed, reset, labels


def states(domain, initial, events):
    active = initial.copy()
    result = [active.copy()]
    for op, pair in events:
        if op == "restore":
            active = initial.copy()
        if op == "apply":
            a, b = pair
            if domain == "lamps":
                active[a] = 1 - active[a]
                active[b] = 1 - active[b]
            else:
                active[a], active[b] = active[b], active[a]
        result.append(active.copy())
    return result


def render(domain, split, names, values, events, language):
    li = LANG.index(language)
    templates = domain, split
    if domain == "order":
        entries = ", ".join(names[values.index(i)] for i in range(3))
    else:
        entries = "; ".join(f"{name} — {value}" for name, value in zip(names, values, strict=True))
    lines = [START[templates][li].format(entries=entries)]
    for op, pair in events:
        if op == "apply":
            a, b = pair
            line = EDIT[templates][li].format(a=names[a], b=names[b])
        elif op == "restore":
            line = RESET[domain][li]
        else:
            line = IDLE[templates][li]
        lines.append(line)
    ends, total = [], 0
    for line in lines:
        total += len(line.encode())
        ends.append(total)
        total += 1
    return "\n".join(lines), ends


def rows(split, seen):
    for index, domain, band, condition, initial, base, twin, edit, repair, labels in worlds(split, seen):
        world_id = f"causal-state-prefix/{split}/{index:04d}"
        for mode, events in (("base", base), ("edit", twin)):
            history = states(domain, initial, events)
            for li, lang in enumerate(LANG):
                names = [ENTITIES[split][lang][i] for i in labels]
                value_words = ROOMS[split][lang] if domain == "places" else LAMPS[lang] if domain == "lamps" else ("1", "2", "3")
                rendered = [[value_words[value] for value in state] for state in history]
                context, ends = render(domain, split, names,
                                       [value_words[value] for value in initial] if domain != "order" else initial,
                                       events, lang)
                row_id = f"{world_id}/{mode}/{lang}"
                identity = dict(id=row_id, world_id=world_id, lang=lang, domain=domain)
                writer = dict(identity, context=context, sentence_ends=ends)
                queries = [dict(id=f"{row_id}/q{i}", text=question.format(a=names[0], b=names[1]))
                           for i, question in enumerate(QUESTIONS[domain][li])]
                final = history[-1]
                if domain == "order":
                    answers = [names[final.index(i)] for i in (0, 2)]
                elif domain == "lamps":
                    empty = ("none", "жодна")[li]
                    answers = [", ".join(name for name, value in zip(names, final, strict=True) if value) or empty,
                               (("no", "yes"), ("ні", "так"))[li][final[0]]]
                else:
                    answers = rendered[-1][:2]
                key = dict(identity, entities=names, values=value_words, state=history,
                           running=[" | ".join(state) for state in rendered], events=events, variant=mode,
                           length_band=band, condition=condition, edited_sentence=edit+1,
                           reset_sentence=repair+1 if condition == "reset" else None,
                           query_answers=[dict(id=query["id"], answer=answer)
                                          for query, answer in zip(queries, answers, strict=True)])
                yield writer, dict(identity, queries=queries), key


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"license": "CC0-1.0", "source": "Original civilian bilingual narratives, BOARD 10860, 10865, 11207",
                "files": {}, "seeds": SEEDS, "worlds_per_cell": PER_CELL}
    seen = set()
    for split in SEEDS:
        records = list(rows(split, seen))
        for slot, part in enumerate(("writer-input", "queries", "key")):
            name = f"{split}-{part}.jsonl.gz"
            text = "".join(json.dumps(record[slot], sort_keys=True, ensure_ascii=False) + "\n" for record in records)
            data = gzip.compress(text.encode(), mtime=0)
            (out / name).write_bytes(data)
            manifest["files"][name] = {"rows": len(records), "sha256": hashlib.sha256(data).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", nargs="?", type=Path, default=Path(__file__).parent / "data")
    build(cli.parse_args().out)
