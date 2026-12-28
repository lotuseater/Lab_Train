"""Generate and verify bilingual recurring schedules with matched boundary changes."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
import gzip
import hashlib
from itertools import product
import json
from math import gcd, lcm
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
LANGS = ("en", "uk")
GRID = tuple(product((0, 1), repeat=2))
FAMILIES = {
    "train": {
        "workbench-checks": ("Shared workbench checks", "Перевірки спільного верстака"),
        "garden-notes": ("Garden observation rounds", "Обходи для спостережень у саду"),
        "print-inspection": ("Print room inspections", "Огляди в друкарні"),
    },
    "held": {
        "gallery-guides": ("Gallery guide rendezvous", "Зустрічі екскурсоводів у галереї"),
        "river-counts": ("Riverside observation schedules", "Розклади спостережень біля річки"),
        "library-carts": ("Library cart arrivals", "Прибуття бібліотечних візків"),
    },
}


@dataclass(frozen=True)
class Schedule:
    start_a: int
    period_a: int
    start_b: int
    period_b: int
    opening: int
    closing: int
    breaks: tuple
    included: bool


def make_world(rng, split, near_empty):
    while True:
        a = rng.choice((12, 15, 18, 20, 24, 30, 36, 40, 45, 60, 75))
        b = rng.choice((16, 18, 24, 25, 30, 36, 40, 48, 60, 75))
        cycle = lcm(a, b)
        if a != b and 36 <= cycle <= 150:
            break
    first = rng.randrange(10, cycle)
    regular_count = (1 if split == "train" else 2) if near_empty else rng.randint(3, 5)
    opening = first - rng.randint(0, min(9, first))
    closing = first + cycle * regular_count
    # An archived break can end at a coincidence. The half-open end matters when it is active.
    covered = (first, first + rng.choice((cycle, rng.randint(1, cycle-1))))
    clear = (first-rng.randint(1, min(first, 9)), first)
    second_break = [(first+cycle, first+cycle+rng.randint(1, cycle-1))] if split == "held" else []
    # Deliberately many worlds qualify for very few slots, including some empty arms.
    return (first % a, a, first % b, b, opening, closing), (covered, clear), second_break


def event_oracle(schedule):
    stop = schedule.closing + schedule.included
    events_a = set(range(schedule.start_a, stop, schedule.period_a))
    events_b = set(range(schedule.start_b, stop, schedule.period_b))
    joint = sorted(t for t in events_a & events_b if t >= schedule.opening)
    allowed = [t for t in joint if not any(start <= t < stop for start, stop in schedule.breaks)]
    return joint, allowed


def minute_oracle(schedule, closed_breaks=False, zero_phase=False):
    coincidences = []
    accepted = []
    for t in range(schedule.opening, schedule.closing + schedule.included):
        da = t - (0 if zero_phase else schedule.start_a)
        db = t - (0 if zero_phase else schedule.start_b)
        if da < 0 or db < 0 or da % schedule.period_a or db % schedule.period_b:
            continue
        coincidences.append(t)
        if all(not (left <= t < right or closed_breaks and t == right) for left, right in schedule.breaks):
            accepted.append(t)
    return coincidences, accepted


def time(t, split):
    if split == "train":
        return str(t)
    return f"{8+t//60:02d}:{t%60:02d}"


def read_time(text, split):
    if split == "train":
        return int(text)
    h, m = map(int, text.split(":"))
    if h < 8 or h > 23 or m > 59:
        raise ValueError("invalid clock time")
    return (h-8)*60 + m


def duration(t, lang):
    h, m = divmod(t, 60)
    hour, minute = ("h", "min") if lang == "en" else ("год", "хв")
    return (f"{h} {hour} {m} {minute}" if m else f"{h} {hour}") if h else f"{m} {minute}"


def render(family, split, language, params, holds, included):
    a, pa, b, pb, low, high = params
    en = language == "en"
    t = lambda x: time(x, split)
    offset = ("Times are elapsed minutes from time zero." if en else "Час наведено у хвилинах від початку відліку.") if split == "train" else (
             "The reference clock starts at 08:00." if en else "Початок відліку — 08:00.")
    if en:
        repeats = [f"Schedule {name} starts at {t(start)} and repeats every {duration(period, language)}."
                   for name, start, period in (("A", a, pa), ("B", b, pb))]
        window = f"Report window: {t(low)} to {t(high)}. Its closing endpoint is {'included' if included else 'excluded'}."
        breaks = [f"{'Active' if active else 'Archived'} break: from {t(begin)} to {t(end)}."
                  for active, (begin, end) in holds]
        task = ("Count only simultaneous events on A and B. The window includes its opening endpoint. Every active "
                "break includes its start and excludes its end. Ignore archived breaks. Write the final count on line one. "
                "List allowed minutes on line two and all coincidences before breaks on line three, each in increasing order. "
                "Use a dash for an empty list. Write every listed time as elapsed minutes from the reference, then explain briefly.")
    else:
        marker = "на позначці" if split == "train" else "о"
        repeats = [f"Розклад {name}: початок {marker} {t(start)}, далі повторення кожні {duration(period, language)}."
                   for name, start, period in (("A", a, pa), ("B", b, pb))]
        window = f"Проміжок звіту: від {t(low)} до {t(high)}. Кінцеву мить {'врахувати' if included else 'пропустити'}."
        breaks = [f"{'Чинна' if active else 'Архівна'} перерва: від {t(begin)} до {t(end)}."
                  for active, (begin, end) in holds]
        task = ("Рахуйте лише одночасні події за розкладами A і B. Початкова межа проміжку входить до нього. "
                "Кожна чинна перерва охоплює свій початок і не охоплює кінець. Архівні перерви ігноруйте. "
                "У першому рядку подайте кількість. У другому перелічіть дозволені хвилини, у третьому — усі збіги "
                "до вилучення перерв. Обидва переліки подайте за зростанням. Порожній перелік позначте рискою. "
                "Час у переліках подавайте у хвилинах від початку відліку. Далі коротко поясніть.")
    if split == "held":
        repeats.reverse()
        breaks.reverse()
    return "\n".join((FAMILIES[split][family][LANGS.index(language)], offset, *repeats, window, *breaks, task))


def parse(prompt, split, lang):
    _, _, schedule1, schedule2, window, *breaks, _ = prompt.splitlines()
    en = lang == "en"
    clock = r"(\d+)" if split == "train" else r"(\d{2}:\d{2})"
    marker = "на позначці" if split == "train" else "о"
    every = (rf"Schedule ([AB]) starts at {clock} and repeats every (.+)\." if en else
             rf"Розклад ([AB]): початок {marker} {clock}, далі повторення кожні (.+)\.")
    starts = {}
    for row in (schedule1, schedule2):
        name, start, period = re.fullmatch(every, row).groups()
        hour_pattern = r"(\d+) h(?: |$)" if en else r"(\d+) год(?: |$)"
        min_pattern = r"(\d+) min$" if en else r"(\d+) хв$"
        hours = re.search(hour_pattern, period)
        minutes = re.search(min_pattern, period)
        starts[name] = (read_time(start, split), (60*int(hours[1]) if hours else 0) + (int(minutes[1]) if minutes else 0))
    text = (rf"Report window: {clock} to {clock}\. Its closing endpoint is (included|excluded)\." if en else
            rf"Проміжок звіту: від {clock} до {clock}\. Кінцеву мить (врахувати|пропустити)\.")
    low, high, ends = re.fullmatch(text, window).groups()
    row_format = (rf"(Active|Archived) break: from {clock} to {clock}\." if en else
                  rf"(Чинна|Архівна) перерва: від {clock} до {clock}\.")
    active = []
    for row in breaks:
        mode, start, end = re.fullmatch(row_format, row).groups()
        if mode in ("Active", "Чинна"):
            active.append((read_time(start, split), read_time(end, split)))
    return Schedule(*starts["A"], *starts["B"], read_time(low, split), read_time(high, split),
                    tuple(sorted(active)), ends in ("included", "врахувати"))


def series(values):
    return " ".join(map(str, values)) if values else "-"


def solution(joint, allowed, schedule, language):
    pa, pb = schedule.period_a, schedule.period_b
    if language == "en":
        explanation = (f"Both schedules coincide every {lcm(pa,pb)} minutes after their first common time. "
                       "Keep the stated reporting endpoints, then remove times inside the active breaks.")
    else:
        explanation = (f"Після першого збігу обидва розклади знову збігаються через кожні {lcm(pa,pb)} хв. "
                       "Враховуємо межі звітного проміжку, а потім вилучаємо часи, що припали на чинні перерви.")
    return "\n".join((str(len(allowed)), series(allowed), series(joint), explanation))


def generate():
    rng = random.Random(740624)
    seen = set()
    for split, families in FAMILIES.items():
        for family in families:
            for w in range(64 if split == "train" else 32):
                while True:
                    params, alternatives, fixed = make_world(rng, split, near_empty=not w % 3)
                    flattened = (*params, *(x for pair in alternatives for x in pair))
                    scale = gcd(*flattened)
                    signature = tuple(x // scale for x in flattened)
                    if signature not in seen:
                        seen.add(signature)
                        break
                group = f"schedule-boundaries-{split}-{family}-{w:03d}"
                for swapped, included in GRID:
                    holds = [(i == swapped, item) for i, item in enumerate(alternatives)] + [(True, item) for item in fixed]
                    schedule = Schedule(*params, tuple(sorted(item for active, item in holds if active)), bool(included))
                    joint, allowed = event_oracle(schedule)
                    if minute_oracle(schedule) != (joint, allowed):
                        raise ValueError("independent oracles disagree")
                    for language in LANGS:
                        prompt = render(family, split, language, params, holds, included)
                        ident = f"{group}-{language}-{swapped}{included}"
                        if parse(prompt, split, language) != schedule:
                            raise ValueError("round trip failed")
                        key = {"id": ident, "group_id": group, "language": language, "family": family,
                               "cell": [swapped, included], "joint": joint, "allowed": allowed}
                        yield split, {"id": ident, "prompt": prompt}, solution(joint, allowed, schedule, language), key


def audit(rows, split):
    report, worlds = Counter(), defaultdict(dict)
    for row, key in rows:
        schedule = parse(row["prompt"], split, key["language"])
        joint, allowed = minute_oracle(schedule)
        if joint != key["joint"] or allowed != key["allowed"]:
            raise ValueError("visible oracle disagrees with key")
        report.update({"rows": 1, "empty_rows": not allowed, "ignore_active_breaks": joint == allowed,
                       "zero_phase": minute_oracle(schedule, zero_phase=True)[1] == allowed,
                       "closed_breaks": minute_oracle(schedule, closed_breaks=True)[1] == allowed,
                       "always_include_closing": minute_oracle(replace(schedule, included=True))[1] == allowed})
        cell = tuple(key["cell"])
        worlds[key["group_id"], key["language"]][cell] = (
            allowed, Counter(re.findall(r"\w+|[^\w\s]", row["prompt"])))
    for grid in worlds.values():
        if set(grid) != set(GRID):
            raise ValueError("incomplete intervention grid")
        for a, b in GRID:
            events, bag = grid[a, b]
            if a == 0:
                other, swapped_bag = grid[1, b]
                if other == events or bag != swapped_bag:
                    raise ValueError("break swap failed to change answer or changed text multiset")
                report["active_break_pairs"] += 1
            if b == 0:
                other = grid[a, 1][0]
                if len(other) != len(events) + 1 or other[:-1] != events:
                    raise ValueError("closing endpoint failed to affect answer")
                report["endpoint_pairs"] += 1
    report["worlds"] = len(worlds) // 2
    return report


def build(out):
    banks, groups = defaultdict(list), defaultdict(list)
    for split, row, response, key in generate():
        groups[split].append((row, key))
        if split == "train":
            banks["train"].append({**row, "response": response, "group_id": key["group_id"],
                                   "language": key["language"], "topic": "mathematics", "source_family": key["family"]})
        else:
            banks["held-input"].append(row)
            banks["held-key"].append(key)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, rows in banks.items():
        payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(gzip.compress(payload.encode(), mtime=0))
        files[path.name] = {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {"id": "schedule-boundaries-20261228", "license": "CC0-1.0", "seed": 740624,
                "files": files, "source": "Original civilian timetable tasks",
                "audit": {split: audit(rows, split) for split, rows in groups.items()},
                "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/"MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE/"data")
    build(p.parse_args().out)
