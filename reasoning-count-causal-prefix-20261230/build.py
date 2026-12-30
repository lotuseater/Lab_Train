"""Build bilingual causal prefix supervision for BOARD 10860 and 10865."""
import argparse
import gzip
import hashlib
import json
import random
from itertools import product
from pathlib import Path

# Each family has its own sentences for start, gain, loss, transfer, no-op and query.
EN = (
    ("The seed library opens with {a} {a_en} in the {left} bin and {b} in the {right} bin.",
     "A donor adds {n} {n_en} to the {who} bin.",
     "The {who} bin loses {n} {n_en} to disposal.",
     "A volunteer moves {n} {n_en} from the {who} bin to the {other} bin.",
     "A volunteer replaces the labels without moving any packets.",
     "How many packets are now in the {who} bin?"),
    ("At the craft table, the {left} tray starts with {a} {a_en} and the {right} tray with {b}.",
     "Someone puts {n} more beads in the {who} tray.",
     "The group uses {n} {n_en} from the {who} tray.",
     "Someone moves {n} {n_en} from the {who} tray into the {other} tray.",
     "Someone wipes the table without touching the contents of either tray.",
     "What is the final number of beads in the {who} tray?"),
    ("The game cupboard has two boxes: {a} {a_en} are in the {left} one and {b} in the {right} one.",
     "The group returns {n} {n_en} to the {who} box.",
     "For a game, the group takes {n} {n_en} out of the {who} box.",
     "The players shift {n} {n_en} from the {who} box to the {other} box.",
     "The group closes both lids, leaving every tile where it was.",
     "At the end, how many tiles does the {who} box contain?"),
    ("Before the swap table opens, the {left} basket holds {a} {a_en}, while the {right} basket holds {b}.",
     "A visitor leaves {n} {n_en} in the {who} basket.",
     "From the {who} basket a visitor picks out {n} {n_en} and keeps them.",
     "The {other} basket receives {n} {n_en} taken out of the {who} basket.",
     "The attendant sets out a sign; no cards change baskets.",
     "What total should the attendant record for the {who} basket?"),
)
UK_FORMS = (("пакет насіння", "пакети насіння", "пакетів насіння", "пакет насіння"),
            ("намистина", "намистини", "намистин", "намистину"), ("плитка", "плитки", "плиток", "плитку"),
            ("картка", "картки", "карток", "картку"))
UK = (
    ("На початку роботи бібліотеки насіння у контейнері «{left}» — {a} {a_item}, а в контейнері «{right}» — {b} {b_item}.",
     "Відвідувач додає {n} {n_item} до контейнера «{who}».",
     "З контейнера «{who}» вилучають {n} {n_item} й викидають їх.",
     "Волонтер перекладає {n} {n_item} з контейнера «{who}» до контейнера «{other}».",
     "Волонтер замінює етикетки, лишаючи все насіння на місці.",
     "Скільки пакетів насіння тепер у контейнері «{who}»?"),
    ("На столі для рукоділля у лотку «{left}» спочатку — {a} {a_item}, а в лотку «{right}» — {b} {b_item}.",
     "До лотка «{who}» кладуть ще {n} {n_item}",
     "Для виробу беруть {n} {n_item} із лотка «{who}».",
     "З лотка «{who}» у лоток «{other}» перекладають {n} {n_item}",
     "Стіл витирають, не чіпаючи вмісту лотків.",
     "Скільки намистин зрештою в лотку «{who}»?"),
    ("В ігровій шафі дві коробки: «{left}» із {a} {a_item} та «{right}» із {b} {b_item}",
     "Гурт повертає {n} {n_item} у коробку «{who}».",
     "Для гри з коробки «{who}» виймають {n} {n_item}",
     "Гурт переміщує {n} {n_item} із коробки «{who}» до коробки «{other}».",
     "Коробки закривають, плитки лишаються на своїх місцях.",
     "Скільки плиток наприкінці в коробці «{who}»?"),
    ("До відкриття столу обміну у кошику «{left}» — {a} {a_item}, а в кошику «{right}» — {b} {b_item}.",
     "Відвідувач залишає {n} {n_item} у кошику «{who}».",
     "Із кошика «{who}» відвідувач забирає собі {n} {n_item}",
     "Кошик «{other}» поповнюється на {n} {n_item} із кошика «{who}».",
     "Черговий ставить табличку; картки лишаються в тих самих кошиках.",
     "Яку кількість карток черговому записати для кошика «{who}»?"),
)
LABELS = {
    "en": ("Maple", "Willow", "Alder", "Cedar", "Reed", "Hazel", "Juniper", "Ash"),
    "uk": ("Клен", "Верба", "Вільха", "Кедр", "Очерет", "Ліщина", "Ялівець", "Ясен"),
}
OPS = ("start", "gain", "lose", "move", "idle")
SPEC = {"train": (108600, 96, (0, 1)), "held": (108650, 32, (2, 3))}


def world(rng, length, large):
    start = [rng.randint(34, 54) if large else rng.randint(12, 23) for _ in range(2)]
    stock = start.copy()
    edit = rng.randrange(2, length - 1)
    idle = rng.choice([i for i in range(1, length) if i != edit])
    events = [["start", *start]]
    for i in range(1, length):
        who, n = rng.randrange(2), rng.randint(1, 4)
        op = "move" if i == edit else "idle" if i == idle else rng.choice(OPS[1:4])
        if stock[who] < n + 3 and op != "idle":
            if i == edit and stock[1 - who] >= n + 3:
                who = 1 - who
            elif i != edit:
                op = "gain"
            else:
                return None
        if op == "idle":
            events.append([op, 0, 0])
            continue
        events.append([op, who, n])
        stock[who] += n if op == "gain" else -n
        if op == "move":
            stock[1 - who] += n
    if abs(stock[0] - stock[1]) in (0, 2):
        return None
    edited = [row.copy() for row in events]
    edited[edit][2] += 1
    return events, edited, edit


def trace(events):
    state = events[0][1:].copy()
    states = [state.copy()]
    for op, who, n in events[1:]:
        if op == "gain":
            state[who] += n
        if op in ("lose", "move"):
            state[who] -= n
        if op == "move":
            state[1-who] += n
        assert min(state) >= 0
        states.append(state.copy())
    return states


def canonical(events):
    flipped = [events[0][:1] + events[0][:0:-1]]
    flipped.extend([op, 1 - who if op != "idle" else 0, n] for op, who, n in events[1:])
    return tuple(map(tuple, min(events, flipped)))


def quantity_form(n, forms, accusative=False):
    if n % 10 == 1 and n % 100 != 11:
        return forms[3 if accusative else 0]
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return forms[1]
    return forms[2]


def render(events, names, templates, forms, noun):
    sentences = []
    for op, who, n in events:
        sentences.append(templates[OPS.index(op)].format(
            a=who, b=n, n=n, left=names[0], right=names[1],
            a_item=quantity_form(who, forms), b_item=quantity_form(n, forms),
            n_item=quantity_form(n, forms, accusative=True),
            a_en=noun if who == 1 else noun + "s", b_en=noun if n == 1 else noun + "s",
            n_en=noun if n == 1 else noun + "s",
            who=names[who] if op != "start" else "", other=names[1-who] if op != "start" else ""))
    prefix = "\n".join(sentences)
    ends, offset = [], 0
    for sentence in sentences:
        offset += len(sentence.encode("utf-8"))
        ends.append(offset)
        offset += 1
    return prefix, ends


def split_rows(split, used):
    seed, count, families = SPEC[split]
    rng = random.Random(seed)
    tasks = list(product(("short", "long"), (False, True), range(count)))
    rng.shuffle(tasks)
    for index, (band, large, _) in enumerate(tasks):
        while True:
            length = rng.choice(range(5, 13) if band == "short" else range(17, 33))
            result = world(rng, length, large)
            if result is None:
                continue
            base, twin, edit = result
            shapes = {canonical(base), canonical(twin)}
            if shapes.isdisjoint(used):
                used.update(shapes)
                break
        world_id = f"count-causal-prefix/{split}/{index:04d}"
        family = families[index % 2]
        label_set = range(4) if split == "train" else range(4, 8)
        labels = rng.sample(label_set, 2)
        for mode, events in (("base", base), ("edit", twin)):
            states = trace(events)
            for lang, families_by_lang in (("en", EN), ("uk", UK)):
                names = [LABELS[lang][label] for label in labels]
                template = families_by_lang[family]
                context, ends = render(events, names, template, UK_FORMS[family], ("packet", "bead", "tile", "card")[family])
                row_id = f"{world_id}/{mode}/{lang}"
                questions = [{"id": f"{row_id}/q{i}", "text": template[-1].format(who=name)} for i, name in enumerate(names)]
                inp = dict(id=row_id, world_id=world_id, lang=lang, context=context,
                           sentence_ends=ends)
                queries = dict(id=row_id, world_id=world_id, lang=lang, queries=questions)
                key = dict(id=row_id, world_id=world_id, lang=lang, edit=mode,
                           edited_sentence=edit + 1, events=events, entities=names, state=states,
                           running=[f"{a} | {b}" for a, b in states], query_answers=[
                               {"id": question["id"], "answer": str(states[-1][i])}
                               for i, question in enumerate(questions)],
                           family=family, length_band=band, initial_stock="large" if large else "small")
                yield inp, queries, key


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    used = set()
    manifest = {"source": "Original synthetic bilingual narratives, BOARD 10860 and 10865",
                "license": "CC0-1.0", "files": {}, "splits": {}}
    for split in SPEC:
        rows = list(split_rows(split, used))
        manifest["splits"][split] = {"worlds": len(rows) // 4, "seed": SPEC[split][0]}
        for col, suffix in enumerate(("writer-input", "queries", "key")):
            name = f"{split}-{suffix}.jsonl.gz"
            raw = "".join(json.dumps(row[col], sort_keys=True, ensure_ascii=False) + "\n" for row in rows)
            data = gzip.compress(raw.encode(), mtime=0)
            (out / name).write_bytes(data)
            manifest["files"][name] = {"rows": len(rows), "sha256": hashlib.sha256(data).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path, nargs="?", default=Path(__file__).parent / "data")
    build(cli.parse_args().out)
