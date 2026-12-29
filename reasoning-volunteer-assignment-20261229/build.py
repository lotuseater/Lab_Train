"""Build paired civilian volunteer assignments and check two exact oracles."""

import argparse
from collections import Counter
from functools import lru_cache
import gzip
import hashlib
from itertools import combinations, permutations
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 8738300
STRATA = ("feasibility", "candidates", "count_only")
PER_STRATUM = 32
SIZE = 5
TEXT = {
    "en": (
        "At a school workshop each station needs one volunteer. Each volunteer may take at most one station and may work only where listed.",
        "Station {station} can be staffed by {people}.",
        "For station {focus}, give the total number of complete assignments and every volunteer who could staff it in one.",
        "Answer on exactly three lines. First give the integer total. Second give the possible volunteer codes separated by spaces, or a dash if there are none. On the third, give any complete assignment as station=volunteer tokens separated by spaces. If the total is zero, give instead any nonempty subset of station codes whose combined eligible volunteers are fewer than the stations, separated by spaces.",
    ),
    "uk": (
        "На шкільній майстерні кожній станції потрібен один волонтер. Кожен волонтер може працювати щонайбільше на одній станції й лише там, де його зазначено.",
        "На станції {station} можуть працювати {people}.",
        "Для станції {focus} назвіть загальну кількість повних розподілів і всіх волонтерів, які можуть працювати на ній у хоча б одному такому розподілі.",
        "Відповідайте рівно трьома рядками. Перший — ціле число. Другий — коди можливих волонтерів через пробіл або дефіс, якщо їх немає. У третьому подайте будь-який повний розподіл у форматі станція=волонтер через пробіл. Якщо кількість дорівнює нулю, натомість подайте через пробіл коди будь-якої непорожньої групи станцій, для якої допущених волонтерів разом менше, ніж станцій.",
    ),
}


def brute(matrix, focus):
    ways = [
        assignment
        for assignment in permutations(range(SIZE))
        if all(v in matrix[s] for s, v in enumerate(assignment))
    ]
    return len(ways), {r[focus] for r in ways}


def count_dp(matrix, fixed_station=None, fixed_volunteer=None):
    @lru_cache(maxsize=None)
    def solve(s, used):
        if s == SIZE:
            return 1
        available = ({fixed_volunteer} & matrix[s]) if s == fixed_station else matrix[s]
        return sum(
            solve(s + 1, used | (1 << v)) for v in available if not (used & (1 << v))
        )

    return solve(0, 0)


def parse_visible(prompt, lang, stations, people):
    head, *lines, question, instructions = prompt.splitlines()
    t = TEXT[lang]
    if head != t[0] or instructions != t[3]:
        raise ValueError("unexpected prompt structure")
    pat = (
        re.escape(t[1])
        .replace(r"\{station\}", r"(?P<station>S[0-9]{3})")
        .replace(r"\{people\}", r"(?P<people>V[0-9]{3}(?:, V[0-9]{3})*)")
    )
    decoded = {}
    for line in lines:
        m = re.fullmatch(pat, line)
        if not m or m["station"] in decoded:
            raise ValueError("unreadable or repeated station")
        decoded[m["station"]] = {
            people.index(person) for person in m["people"].split(", ")
        }
    focuses = [
        i for i, code in enumerate(stations) if question == t[2].format(focus=code)
    ]
    if len(focuses) != 1:
        raise ValueError("ambiguous question")
    return [decoded[s] for s in stations], focuses[0]


def signature(matrix):
    # Canonical under person renaming with fixed (rendered) station order.
    return tuple(
        sorted(
            tuple(s for s, roster in enumerate(matrix) if v in roster)
            for v in range(SIZE)
        )
    )


def structures():
    rng = random.Random(SEED)
    census = Counter()
    seen = set()
    for _ in range(150_000):
        matrix = [{v for v in range(SIZE) if rng.random() < 0.48} for _ in range(SIZE)]
        if any(not s for s in matrix) or len(set.union(*matrix)) != SIZE:
            continue
        a, b = rng.sample(range(SIZE), 2)
        left, right = sorted(matrix[a] - matrix[b]), sorted(matrix[b] - matrix[a])
        if not left or not right:
            continue
        u, v = rng.choice(left), rng.choice(right)
        swap = list(matrix)
        swap[a] = (matrix[a] - {u}) | {v}
        swap[b] = (matrix[b] - {v}) | {u}
        focus = rng.randrange(SIZE)
        baseline = brute(matrix, focus)
        changed = brute(swap, focus)
        if not baseline[0] and not changed[0]:
            continue
        if (baseline[0] == 0) != (changed[0] == 0):
            tag = "feasibility"
        elif baseline[1] != changed[1]:
            tag = "candidates"
        elif baseline[0] != changed[0]:
            tag = "count_only"
        else:
            continue
        sigs = {signature(matrix), signature(swap)}
        if len(sigs) < 2 or seen & sigs or census[tag] >= PER_STRATUM:
            continue
        seen.update(sigs)
        census[tag] += 1
        yield matrix, swap, focus, tag
        if all(census[tag] == PER_STRATUM for tag in STRATA):
            return
    raise ValueError(f"incomplete stratum counts {census}")


def rows():
    rng = random.Random(SEED ^ 37)
    for i, (matrix, swap, focus, tag) in enumerate(structures()):
        stations = [f"S{x}" for x in rng.sample(range(110, 990), SIZE)]
        people = [f"V{x}" for x in rng.sample(range(110, 990), SIZE)]
        order = rng.sample(range(SIZE), SIZE)
        world = hashlib.sha256(f"school-assignment/{SEED}/{i}".encode()).hexdigest()
        for lang in TEXT:
            for arm, graph in enumerate((matrix, swap)):
                t = TEXT[lang]
                lines = [
                    t[1].format(
                        station=stations[s],
                        people=", ".join(people[v] for v in sorted(graph[s])),
                    )
                    for s in order
                ]
                prompt = "\n".join(
                    (t[0], *lines, t[2].format(focus=stations[focus]), t[3])
                )
                visible, target = parse_visible(prompt, lang, stations, people)
                expected, choices = brute(graph, focus)
                if count_dp(visible) != expected:
                    raise ValueError("independent count disagrees")
                if {v for v in range(SIZE) if count_dp(visible, target, v)} != choices:
                    raise ValueError("independent candidates disagree")
                deficient = [
                    subset
                    for k in range(1, SIZE + 1)
                    for subset in combinations(range(SIZE), k)
                    if len(set.union(*(graph[s] for s in subset))) < k
                ]
                if bool(deficient) != (expected == 0):
                    raise ValueError("matching feasibility contradicts Hall witness")
                ident = hashlib.sha256(
                    ("school-assignment-row/" + prompt).encode()
                ).hexdigest()
                yield {"id": ident, "prompt": prompt}, {
                    "id": ident,
                    "world_id": world,
                    "language": lang,
                    "stratum": tag,
                    "arm": arm,
                    "count": expected,
                    "candidates": sorted(people[v] for v in choices),
                    "stations": {
                        stations[s]: sorted(people[v] for v in graph[s])
                        for s in range(SIZE)
                    },
                }


def build(out):
    records = sorted(rows(), key=lambda pair: pair[0]["id"])
    if len({p["id"] for p, _ in records}) != len(records):
        raise ValueError("repeated prompt")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "source": "Original bilingual school workshop text",
        "worlds": PER_STRATUM * len(STRATA),
        "split": "held_only",
        "files": {},
        "rows_by_stratum": Counter(k["stratum"] for _, k in records),
    }
    for slot, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        payload = gzip.compress(
            "".join(
                json.dumps(row[slot], sort_keys=True, ensure_ascii=False) + "\n"
                for row in records
            ).encode(),
            mtime=0,
        )
        (out / name).write_bytes(payload)
        manifest["files"][name] = {
            "rows": len(records),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", default=HERE / "data", type=Path)
    build(cli.parse_args().out)
