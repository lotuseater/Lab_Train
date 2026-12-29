"""Bitemporal everyday arithmetic with matched stale and current perturbations."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import sqlite3

HERE = Path(__file__).resolve().parent
FIELDS = ("R", "N", "X", "D", "B")
MODES = ("retro", "prospective", "withdraw", "expiry", "stable")
ARMS = ("base", "stale", "current")
LANGUAGES = ("en", "uk")
# Fields are rate, multiplicity, optional extra, fixed deduction, repetitions.
DOMAINS = {
    "train": (
        ("Market flower orders", "Замовлення квітів на ринку",
         "price per bouquet|bouquets per order|packing fee|voucher|orders",
         "ціна букета|букетів у замовленні|плата за пакування|знижка|замовлень"),
        ("Bakery deliveries", "Доставки пекарні",
         "loaves per crate|crates per delivery|extra loaves|reserved loaves|deliveries",
         "буханців у ящику|ящиків у доставці|додаткові буханці|зарезервовані буханці|доставок"),
        ("Choir practice", "Репетиції хору",
         "minutes per piece|pieces per block|setup minutes|minutes saved|blocks",
         "хвилин на твір|творів у блоці|хвилини підготовки|заощаджені хвилини|блоків"),
        ("Garden workshop budget", "Бюджет майстерні в саду",
         "cost per kit|kits per group|extra fee|rebate|groups",
         "вартість набору|наборів на групу|додаткова плата|повернення коштів|груп"),
        ("Walk in the park", "Прогулянка парком",
         "metres per segment|segments per lap|detour metres|shortcut metres|laps",
         "метрів на відрізок|відрізків на коло|метри обхідного шляху|зекономлені метри|кіл"),
    ),
    "held": (
        ("Bookshop poster orders", "Замовлення плакатів у книгарні",
         "price per print|prints per parcel|wrapping fee|coupon|parcels",
         "ціна відбитка|відбитків у пакунку|плата за обгортання|купон|пакунків"),
        ("Museum booklet shipment", "Доставка музейних буклетів",
         "booklets per box|boxes per shipment|extra booklets|booklets kept aside|shipments",
         "буклетів у коробці|коробок у доставці|додаткові буклети|відкладені буклети|доставок"),
        ("Pottery class timetable", "Розклад заняття з гончарства",
         "minutes per demonstration|demonstrations per session|cleanup minutes|minutes saved|sessions",
         "хвилин на показ|показів за заняття|хвилини прибирання|заощаджені хвилини|занять"),
        ("Reading festival budget", "Бюджет читацького фестивалю",
         "cost per folder|folders per stall|delivery fee|refund|stalls",
         "вартість теки|тек на стенд|плата за доставку|повернення коштів|стендів"),
        ("Museum walking route", "Піший маршрут музеєм",
         "metres per corridor|corridors per circuit|detour metres|metres saved|circuits",
         "метрів на коридор|коридорів на коло|метри обходу|заощаджені метри|кіл"),
    ),
}
TEXT = {
    "en": {
        "policy": "Read the log as of the observation day and for the effective day. Use only notices logged by the observation day. Changes take effect on their start day. A replacement or cancellation ends the previous notice from that day, even if the replacement later expires. An end day is excluded. Use zero for X when inactive. A reprint gives no new evidence. An independent confirmation counts as a second supporting ID while the confirmed notice is active.",
        "calc": "Work in order: multiply R by N, add X, subtract D if listed, then multiply by B if listed.",
        "ask": "Observation day {}. Effective day {}.",
        "answer": "Give one operation and its result per line in the form a * b = c, a + b = c, or a - b = c. Then write Support: followed by the controlling IDs (include a cancellation or expired controlling notice) and Answer: followed by the total.",
        "words": ("put", "replace", "withdraw", "draft", "copy", "confirm"),
        "labels": ("Support", "Answer"),
    },
    "uk": {
        "policy": "Візьміть записи, оприлюднені не пізніше дня спостереження, і визначте стан на день чинності. Заміна або скасування припиняє дію попереднього запису від дня початку. Після закінчення заміни попередній запис не відновлюється. Кінцевий день не входить до строку. Якщо X не діє, беріть нуль. Повторна публікація не є новим підтвердженням. Незалежне підтвердження додає код джерела, поки підтверджений запис діє.",
        "calc": "Виконайте дії в такому порядку: помножте R на N, додайте X, відніміть D, якщо його наведено, і помножте на B, якщо його наведено.",
        "ask": "День спостереження {}. День чинності {}.",
        "answer": "На кожному рядку запишіть одну дію з результатом у формі a * b = c, a + b = c або a - b = c. Потім запишіть Джерела: і коди визначальних записів, включно зі скасуванням чи записом, строк якого закінчився. Наприкінці запишіть Відповідь: і підсумок.",
        "words": ("встановлено", "замінено", "скасовано", "чернетка", "передрук", "підтверджено"),
        "labels": ("Джерела", "Відповідь"),
    },
}
OPS = ("put", "replace", "withdraw", "draft", "copy", "confirm")


@dataclass(frozen=True)
class Notice:
    id: str
    field: str
    op: str
    observed: int
    start: int
    end: int
    value: int | None
    source: str
    prior: str = "-"


def make_log(rng, mode, steps, independent, serial, equal):
    rate = rng.randint(3, 26)
    units = rng.randint(2, 17)
    extra = rate if equal else rng.choice([n for n in range(2, 27) if n != rate])
    stale = rng.choice([n for n in range(2, 30) if n != extra])
    cap = 8 if mode == "expiry" else 12
    sources = ("Mia", "Halyna") if serial % 2 else ("Oleksandra", "Lev")
    prefix = "Q" if serial % 2 else "LOG"

    def record(i, field, op, observed, start, end, value, source=0, prior="-"):
        return Notice(f"{prefix}{i}", field, op, observed, start, end, value, sources[source], prior)

    first = record(1, "X", "draft" if mode == "stable" else "put", 1, 1, 12, stale)
    second = record(2, "X", "put" if mode == "stable" else "replace",
                    4, 3, cap, extra, prior=first.id if mode != "stable" else "-")
    updates = [
        first, second, record(3, "R", "put", 2, 1, 12, rate),
        record(4, "N", "put", 2, 1, 12, units),
        record(5, "X", "confirm" if independent else "copy", 5, 3, cap, extra,
               source=int(independent), prior=second.id),
    ]
    if steps >= 3:
        updates.append(record(6, "D", "put", 3, 1, 12, rng.randint(1, min(rate * units - 1, 14))))
    if steps == 4:
        updates.append(record(7, "B", "put", 3, 1, 12, rng.randint(2, 6)))
    if mode in ("retro", "prospective", "withdraw"):
        value = None if mode == "withdraw" else rng.choice([n for n in range(2, 27) if n != extra])
        updates.append(record(8, "X", "withdraw" if mode == "withdraw" else "replace", 8,
                              7 if mode == "prospective" else 4, 12, value, prior=second.id))
    revision_count = min(steps, 1 + (serial // 2) % 3) if mode != "stable" else 0
    if revision_count >= 2:
        initial = next(n for n in updates if n.field == "R")
        updates.append(record(9, "R", "replace", 7, 4, 12, rate + rng.randint(1, 8),
                              prior=initial.id))
    if revision_count >= 3:
        initial = next(n for n in updates if n.field == "D")
        updates.append(record(10, "D", "replace", 8, 7, 12, initial.value - 1,
                              prior=initial.id))
    return updates


def operative(log, observed, effective, shortcut=None):
    """Resolve current notices by eligibility and explicit supersession."""
    if shortcut == "latest":
        observed = 12
    active = [n for n in log if n.observed <= observed and
              (n.start <= effective or shortcut == "ignore_valid")]
    retired = {n.prior for n in active if n.op in {"replace", "withdraw"}}
    heads = {n.field: n for n in active if n.op in {"put", "replace", "withdraw"}
             and n.id not in retired}
    values = {}
    support = {}
    for field, n in heads.items():
        live = n.op != "withdraw" and (effective < n.end or shortcut == "ignore_valid")
        values[field] = n.value if live else 0
        evidence = [n.id]
        if live:
            evidence.extend(a.id for a in active if a.prior == n.id and
                            (a.op == "confirm" or a.op == "copy" and shortcut == "count_copies"))
        support[field] = evidence
    return values, support


def arithmetic(values, support):
    worked = []
    for field in FIELDS:
        if field in values:
            kind = "derived" if field == "X" and values[field] == 0 else "copied"
            worked.append(dict(kind=kind, id=field, value=values[field], support=support[field]))
    ops = [("*", "N"), ("+", "X")]
    ops += [("-", "D")] if "D" in values else []
    ops += [("*", "B")] if "B" in values else []
    left, total = "R", values["R"]
    derived = []
    for index, (op, right) in enumerate(ops, 1):
        target = f"S{index}"
        value = values[right]
        result = total * value if op == "*" else total + value if op == "+" else total - value
        worked += [dict(kind="operator", id=target, operator=op),
                   dict(kind="derived", id=target, operator=op, inputs=[left, right],
                        operands=[total, value], value=result)]
        derived.append(f"{total} {op} {value} = {result}")
        left, total = target, result
    return worked, derived, total


def render(split, domain, lang, log, observed, effective, steps):
    case = DOMAINS[split][domain]
    names = case[3 if lang == "uk" else 2].split("|")
    legend = ", ".join(f"{field} = {name}" for field, name in zip(FIELDS, names) if
                       field in {"R", "N", "X"} or field == "D" and steps >= 3 or field == "B" and steps == 4)
    text = TEXT[lang]
    lines = []
    for n in log:
        label = text["words"][OPS.index(n.op)]
        value = "-" if n.value is None else n.value
        if split == "train":
            lines.append(f"{n.id} [{n.source}]: {label} {n.field} = {value} ({n.prior}); "
                         f"{'logged' if lang == 'en' else 'опр.'} {n.observed}; "
                         f"{'valid' if lang == 'en' else 'чин.'} [{n.start},{n.end}).")
        else:
            lines.append(f"{n.observed} | {n.id} | {n.source} | [{n.start},{n.end}) | "
                         f"{n.field}: {value} | {label} | {n.prior}.")
    if split == "held":
        table = (
            "Log columns: observation day, ID, source, validity interval, field and value, action, previous ID."
            if lang == "en" else
            "Стовпці журналу: день публікації, код, джерело, строк чинності, поле і значення, дія, попередній код."
        )
        lines.insert(0, table)
    return "\n".join((case[lang == "uk"] + ".", legend + ".", text["policy"],
                      *lines, text["ask"].format(observed, effective), text["calc"], text["answer"]))


TRAIN_LINE = re.compile(
    r"^(\w+) \[(\w+)\]: (\S+) ([RNXDB]) = (\d+|-) \((\w+|-)\); "
    r"(?:logged|опр\.) (\d+); (?:valid|чин\.) \[(\d+),(\d+)\)\.$")
HELD_LINE = re.compile(r"^(\d+) \| (\w+) \| (\w+) \| \[(\d+),(\d+)\) \| "
                       r"([A-Z]\d*): (\d+|-) \| (\S+) \| (\w+|-)\.$")


def visible_sql(prompt, split, lang, db):
    """Reparse rendered notices, then replay current heads by receipt order in SQL."""
    action = dict(zip(TEXT[lang]["words"], OPS, strict=True))
    pattern = TRAIN_LINE if split == "train" else HELD_LINE
    db.execute("delete from events")
    for line in prompt.splitlines():
        match = pattern.fullmatch(line)
        if match is None:
            continue
        if split == "train":
            rid, source, op, field, value, prior, obs, start, end = match.groups()
        else:
            obs, rid, source, start, end, field, value, op, prior = match.groups()
        db.execute("insert into events values (?,?,?,?,?,?,?,?,?)",
                   (rid, field, action[op], int(obs), int(start), int(end),
                    None if value == "-" else int(value), source, prior))
    cutoff = TEXT[lang]["ask"].format(r"(\d+)", r"(\d+)")
    observed, effective = map(int, re.search(cutoff, prompt).groups())
    cursor = db.execute("""
        with eligible as (
          select * from events where observed<=? and valid_from<=?
        ), current as (
          select *, row_number() over(partition by field order by observed desc) as rn
          from eligible where op in ('put','replace','withdraw') and field in ('R','N','X','D','B')
        )
        select field, case when op='withdraw' or valid_end<=? then 0 else val end, id, op, valid_end
        from current where rn=1
    """, (observed, effective, effective))
    values, evidence = {}, {}
    for field, value, rid, op, end in cursor:
        values[field] = value
        evidence[field] = [rid]
        if op != "withdraw" and effective < end:
            evidence[field] += [r[0] for r in db.execute(
                "select id from events where op='confirm' and prior=? and observed<=? and valid_from<=?",
                (rid, observed, effective),
            )]
    rate, units, extra = map(values.__getitem__, ("R", "N", "X"))
    total = (rate * units + extra - values.get("D", 0)) * values.get("B", 1)
    return values, evidence, total


def response(lang, operations, evidence, total):
    label, answer = TEXT[lang]["labels"]
    return "\n".join((*operations, f"{label}: {' '.join(evidence)}", f"{answer}: {total}"))


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())
    return dict(rows=len(rows), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def generate(split, initial_worlds):
    rng = random.Random(9857 if split == "train" else 9866)
    inputs, keys, census = [], [], Counter()
    shortcuts = defaultdict(Counter)
    db = sqlite3.connect(":memory:")
    db.execute("create table events(id primary key, field, op, observed, valid_from, valid_end, val, source, prior)")
    repeats = 4 if split == "train" else 2
    for domain, steps, mode in product(DOMAINS[split], (2, 3, 4), MODES):
        district = DOMAINS[split].index(domain)
        repetitions = repeats * (4 if mode == "stable" else 1)
        for n in range(repetitions):
            serial = census["worlds"]
            world = f"dated-arith/{split}/{serial:04d}"
            reverse = n % 2 == 1
            independent = (n + district + steps) % 2 == 1
            equal = (n + district // 2 + steps) % 2 == 1
            while True:
                source = make_log(rng, mode, steps, independent, serial, equal)
                identity = (mode, tuple((r.field, r.op, r.value) for r in source))
                if identity not in initial_worlds:
                    initial_worlds.add(identity)
                    break
            source.sort(key=lambda n: (n.observed, n.id), reverse=reverse)
            stale_id = next(n.id for n in source if n.id in {"Q1", "LOG1"})
            current_id = next(n.id for n in source if n.field == "N")
            increments = {"base": 0, "stale": rng.randint(3, 8), "current": rng.randint(2, 6)}
            altered = {}
            for arm in ARMS:
                target = stale_id if arm == "stale" else current_id
                altered[arm] = [
                    replace(r, value=r.value + increments[arm])
                    if r.id == target and increments[arm] else r for r in source
                ]

            updated_fields = len({r.field for r in source if r.op in {"replace", "withdraw"}})
            census.update(worlds=1, **{mode: 1, f"steps_{steps}": 1,
                          f"revised_fields_{updated_fields}": 1,
                          "new_first" if reverse else "new_last": 1,
                          "independent" if independent else "repeat": 1,
                          "equal_rate_extra" if equal else "unequal_rate_extra": 1})
            for observed, effective, lang in product((6, 9), (5, 8), LANGUAGES):
                totals = {}
                for arm, log in altered.items():
                    ident = f"{world}/{lang}/{observed}-{effective}/{arm}"
                    prompt = render(split, district, lang, log, observed, effective, steps)
                    values, support = operative(log, observed, effective)
                    worked, equations, total = arithmetic(values, support)
                    if visible_sql(prompt, split, lang, db) != (values, support, total):
                        raise ValueError(f"independent SQL disagrees: {ident}")
                    evidence = sorted(e for ids in support.values() for e in ids)
                    totals[arm] = total
                    response_text = response(lang, equations, evidence, total)
                    row = dict(id=ident, prompt=prompt)
                    key = dict(id=ident, world_id=world, language=lang, domain=district,
                               mode=mode, arm=arm, observed=observed, effective=effective,
                               statements=[asdict(r) for r in log],
                               changes=[dict(id=r.id, supersedes=r.prior, action=r.op) for r in log
                                        if r.op in {"replace", "withdraw"}],
                               evidence=evidence, worked=worked, equations=equations, answer=total)
                    if split == "train":
                        row.update(key, group_id=world, topic="mathematics", response=response_text)
                    inputs.append(row)
                    keys.append(key)
                    for cell in ("all", mode, f"steps_{steps}"):
                        c = shortcuts[cell]
                        c.update(rows=1)
                        for name in ("latest", "ignore_valid", "count_copies"):
                            short_values, short_support = operative(log, observed, effective, name)
                            _, _, short_total = arithmetic(short_values, short_support)
                            short_ids = sorted(e for ids in short_support.values() for e in ids)
                            c[f"{name}_answer"] += short_total == total
                            c[f"{name}_support"] += short_ids == evidence
                            c[f"{name}_joint"] += short_total == total and short_ids == evidence
                if totals["base"] != totals["stale"] or totals["base"] == totals["current"]:
                    raise ValueError(f"failed twin at {world}/{observed}/{effective}")
    db.close()
    rng.shuffle(inputs)
    return inputs, keys, census, shortcuts


def build(out):
    out.mkdir(exist_ok=True, parents=True)
    worlds = set()
    train, _, train_census, train_shortcuts = generate("train", worlds)
    prompts, held_keys, held_census, held_shortcuts = generate("held", worlds)
    files = {
        "train.jsonl.gz": write(out / "train.jsonl.gz", train),
        "held-input.jsonl.gz": write(out / "held-input.jsonl.gz", prompts),
        "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", held_keys),
    }
    manifest = dict(
        license="CC0-1.0", source="Original bilingual civilian dated arithmetic",
        files=files, train=train_census, held=held_census,
        shortcuts={"train": train_shortcuts, "held": held_shortcuts},
    )
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def parse(text, lang, equation_count):
    lines = text.strip().splitlines()
    if len(lines) != equation_count + 2:
        return None, None, None
    label, answer = TEXT[lang]["labels"]
    ids = re.fullmatch(rf"{label}: ((?:[A-Z]+\d+)(?: [A-Z]+\d+)*)", lines[-2])
    total = re.fullmatch(rf"{answer}: (\d+)", lines[-1])
    equations = [re.sub(r"\s+", " ", line.strip()) for line in lines[:-2]]
    return equations, sorted(ids[1].split()) if ids else None, int(total[1]) if total else None


def score(keys, predictions):
    ids = {row["id"] for row in keys}
    answers = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in ids or ident in answers or not isinstance(answer, str):
            raise ValueError(f"unexpected prediction: {ident}")
        answers[ident] = answer
    fields, quartets, twins, worlds = (defaultdict(Counter), defaultdict(list),
                                      defaultdict(list), defaultdict(list))
    for row in keys:
        ident, lang, world = row["id"], row["language"], row["world_id"]
        equations, evidence, total = parse(answers.get(ident, ""), lang, len(row["equations"]))
        steps_ok = equations == row["equations"]
        ids_ok = evidence == row["evidence"]
        answer_ok = total == row["answer"]
        complete = steps_ok and ids_ok and answer_ok
        for cell in ("all", lang, row["mode"]):
            fields[cell].update(rows=1, missing=ident not in answers, steps=steps_ok,
                                support=ids_ok, answer=answer_ok, complete=complete)
        quartets[world, lang, row["arm"]].append(complete)
        twins[world, lang, row["observed"], row["effective"]].append(complete)
        worlds[world].append(complete)
    return dict(fields=fields, quartets=Counter(total=len(quartets), complete=sum(
                    len(x) == 4 and all(x) for x in quartets.values())),
                twins=Counter(total=len(twins), complete=sum(len(x) == 3 and all(x) for x in twins.values())),
                worlds=Counter(total=len(worlds), complete=sum(len(x) == 24 and all(x) for x in worlds.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
