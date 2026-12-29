"""Factorial held diagnostics for restoration, distractor load and query position."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from itertools import product
import json
from pathlib import Path
import random
import sqlite3

from panel import (
    ARMS, DOMAINS, FIELDS, HERE, LANGUAGES, Notice, TEXT, arithmetic, make_log,
    operative, parse, read, render, visible_sql, write,
)

LOADS = (0, 4, 12)
POSITIONS = ("before", "after")
MODES = ("withdrawn", "restored")
DOMAINS_USED = (0, 1, 3, 4)
SCENARIOS = (
    ("Community postcard orders", "Замовлення листівок у громаді", "price per postcard|postcards in a packet|wrapping charge|discount|packets", "ціна листівки|листівок у пакунку|плата за пакування|знижка|пакунків"),
    ("Workshop pencil deliveries", "Постачання олівців до майстерні", "pencils per case|cases per delivery|extra pencils|pencils kept aside|deliveries", "олівців у коробці|коробок у доставці|додаткові олівці|відкладені олівці|доставок"),
    ("Community print budget", "Бюджет друку для громади", "price per guide|guides per table|setup fee|rebate|tables", "ціна путівника|путівників на стіл|плата за підготовку|повернення коштів|столів"),
    ("Promenade walking route", "Піший маршрут набережною", "metres per leg|legs per lap|detour metres|shortcut metres|laps", "метрів на ділянку|ділянок на коло|метри обходу|метри скорочення|кіл"),
)


def render_extension(domain, lang, log, observed, effective, steps, position):
    # Reuse the #330 format but retell the quantitative fields in four fresh settings.
    core = render("held", domain, lang, log, observed, effective, steps).splitlines()
    context = SCENARIOS[DOMAINS_USED.index(domain)]
    core[0] = context[lang == "uk"] + "."
    names = context[3 if lang == "uk" else 2].split("|")
    core[1] = ", ".join(f"{field} = {name}" for field, name in zip(FIELDS[:steps + 1], names)) + "."
    policy = (
        "A replacement of a cancellation explicitly restores the field from the replacement's start day. The table may also include unrelated fields marked U."
        if lang == "en" else
        "Заміна запису про скасування явно відновлює поле від початкового дня нового запису. У таблиці можуть бути сторонні поля з літерою U."
    )
    head, journal, question = [*core[:3], policy], core[3:-3], core[-3:]
    ordered = (*question, *journal) if position == "before" else (*journal, *question)
    return "\n".join((*head, *ordered))


def additions(rng, serial):
    source = "Taisia" if serial % 2 else "Ivo"
    return [Notice(f"ALT{i}", f"U{i}", "put", rng.randint(3, 11),
                   rng.randint(1, 6), 12, rng.randint(2, 30), source)
            for i in range(1, 13)]


def fingerprint(notices):
    return tuple(sorted((r.field, r.op, r.observed, r.start, r.end, r.value)
                        for r in notices if r.field in FIELDS))


def from_key(row):
    return fingerprint(Notice(**n) for n in row["statements"])


def build(out):
    rng = random.Random(9874)
    old_train = read(HERE / "data/train.jsonl.gz")
    old_held = read(HERE / "data/held-key.jsonl.gz")
    protected = {from_key(row) for row in (*old_train, *old_held)}
    rows, keys = [], []
    shortcuts = defaultdict(Counter)
    contexts = Counter()
    db = sqlite3.connect(":memory:")
    db.execute("create table events(id primary key, field, op, observed, valid_from, valid_end, val, source, prior)")
    for index, (domain, steps, mode, repeat) in enumerate(product(DOMAINS_USED, (2, 3, 4), MODES, range(2))):
        world = f"revival-held/{index:03d}"
        independent = (domain + steps + repeat) % 2 == 0
        reverse = repeat == 1
        source = make_log(rng, "stable", steps, independent, index, (domain + repeat) % 2 == 0)
        initial, active = source[:2]
        source[0] = replace(initial, op="put")
        source[1] = replace(active, op="replace", prior=initial.id)
        closed = Notice("END1", "X", "withdraw", 6, 4, 12, None, active.source, active.id)
        source.append(closed)
        if mode == "restored":
            value = rng.choice([x for x in range(2, 29) if x not in (initial.value, active.value)])
            source.append(Notice("NEW1", "X", "replace", 10, 7, 12, value, active.source, closed.id))
        source.sort(key=lambda n: (n.observed, n.id), reverse=reverse)
        if fingerprint(source) in protected:
            raise ValueError("reused contributing history")
        protected.add(fingerprint(source))
        contexts.update(worlds=1, **{mode: 1, f"steps_{steps}": 1,
                                   "independent" if independent else "reprint": 1})
        extras = additions(rng, index)
        for obs, effective, arm, lang in product((5, 11), (5, 8), ARMS, LANGUAGES):
            core = [
                replace(n, value=n.value + 3)
                if arm == "stale" and n.id == initial.id or arm == "current" and n.field == "N" else n
                for n in source
            ]
            values, evidence = operative(core, obs, effective)
            worked, equations, answer = arithmetic(values, evidence)
            ids = sorted(id for group in evidence.values() for id in group)
            latest_values, latest_ids = operative(core, obs, effective, "latest")
            resurrect = dict(values)
            if values["X"] == 0:
                resurrect["X"] = active.value
            no_revive = dict(values)
            if "NEW1" in ids:
                no_revive["X"] = 0
            for load, position in product(LOADS, POSITIONS):
                ident = f"{world}/{lang}/{obs}-{effective}/{arm}/{load}/{position}"
                log = core + extras[:load]
                prompt = render_extension(domain, lang, log, obs, effective, steps, position)
                if visible_sql(prompt, "held", lang, db) != (values, evidence, answer):
                    raise ValueError(f"SQL disagrees at {ident}")
                if db.execute("select count(*) from events").fetchone()[0] != len(log):
                    raise ValueError(f"SQL omitted visible statements at {ident}")
                rows.append(dict(id=ident, prompt=prompt))
                keys.append(dict(id=ident, world_id=world, language=lang, arm=arm, observed=obs,
                                 effective=effective, load=load, position=position, mode=mode,
                                 statements=[asdict(n) for n in log], evidence=ids, equations=equations,
                                 worked=worked, answer=answer))
                for cell in ("all", mode):
                    c = shortcuts[cell]
                    c.update(rows=1)
                    for label, numbers in (("latest", latest_values), ("resurrect", resurrect),
                                           ("never_restore", no_revive)):
                        c[f"{label}_answer"] += arithmetic(numbers, evidence)[2] == answer
                    c["latest_support"] += sorted(id for group in latest_ids.values() for id in group) == ids
    db.close()
    rng.shuffle(rows)
    out.mkdir(exist_ok=True, parents=True)
    files = {"held-input.jsonl.gz": write(out / "held-input.jsonl.gz", rows),
             "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys)}
    manifest = dict(license="CC0-1.0", split="held", files=files,
                    provenance="Fresh bilingual civil settings and journal histories",
                    worlds=contexts, shortcuts=shortcuts, total_rows=len(rows))
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def score(keys, predictions):
    valid = {r["id"] for r in keys}
    supplied = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in valid or ident in supplied or not isinstance(answer, str):
            raise ValueError(f"invalid prediction: {ident}")
        supplied[ident] = answer
    stats, quartets, factor_worlds, twins = (defaultdict(Counter), defaultdict(list),
                                               defaultdict(list), defaultdict(list))
    for row in keys:
        ident = row["id"]
        lang = row["language"]
        lines, support, answer = parse(supplied.get(ident, ""), lang, len(row["equations"]))
        full = (lines, support, answer) == (row["equations"], row["evidence"], row["answer"])
        factor = f'{row["load"]}/{row["position"]}'
        stats["all"].update(rows=1, missing=ident not in supplied, complete=full)
        for cell in (factor, f'{row["mode"]}/{factor}', f"{lang}/{factor}"):
            stats[cell].update(rows=1, answer=answer == row["answer"], support=support == row["evidence"],
                               steps=lines == row["equations"], complete=full)
        quartets[row["world_id"], lang, factor, row["arm"]].append(full)
        factor_worlds[row["world_id"], factor].append(full)
        twins[row["world_id"], lang, factor, row["observed"], row["effective"]].append(full)
    cutoffs, worlds, value_twins = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for (_, _, factor, _), rows in quartets.items():
        cutoffs[factor].update(total=1, complete=len(rows) == 4 and all(rows))
    for (_, factor), rows in factor_worlds.items():
        worlds[factor].update(total=1, complete=len(rows) == 24 and all(rows))
    for (_, _, factor, _, _), rows in twins.items():
        value_twins[factor].update(total=1, complete=len(rows) == 3 and all(rows))
    return dict(rows=stats, cutoff_quartets=cutoffs, value_twins=value_twins, bilingual_worlds=worlds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "restoration")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), indent=2, sort_keys=True))
