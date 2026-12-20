"""Solve archived direction prompts and exercise pairs directly from the displayed text."""
from collections import Counter, defaultdict
import gzip
import io
import json
from math import cos, sin, radians
from pathlib import Path
import re
import unittest

import spatial_review as sr

DIRECTIONS = {
    "en": "north north-east east south-east south south-west west north-west".split(),
    "uk": "північ|північний схід|схід|південний схід|південь|південний захід|захід|північний захід".split("|"),
}


def archived():
    base = Path(__file__).resolve().parents[1]
    folder = base/"all-topics-20261215/release"
    with gzip.open(base/"practice-20261220/changes.jsonl.gz") as log:
        excluded = {x["id"] for x in map(json.loads, log) if x["action"] == "exclude"}
    files = sorted(folder.glob("train.jsonl.gz.part*"))
    with gzip.open(io.BytesIO(b"".join(p.read_bytes() for p in files))) as rows:
        for raw in rows:
            if b"sp-train-orientation-" in raw or b"sp-train-navigation-2-" in raw:
                row = json.loads(raw)
                if row["id"] not in excluded:
                    yield row


def solve(text, lang, around=180):
    directions = DIRECTIONS[lang]
    intro, steps, query = text.split("\n\n")
    start = re.findall(r"\((-?\d+), (-?\d+)\)", intro)
    if start:
        x, y = map(int, start[0])
    statement = intro.strip(".").split(". ")[-1] if start else intro.split(".")[0]
    # Ukrainian diagonal names end with one of the cardinal words.
    heading = directions.index(max((d for d in directions if statement.endswith(" "+d)), key=len))
    for step in steps.splitlines():
        action = step.split(". ", 1)[1].lower()
        digits = re.findall(r"\d+", action)
        if "квадрат" in action or "square" in action:
            if not start or heading % 2:
                raise ValueError("unexpected move")
            length = int(digits[0])
            x += [0,1,0,-1][heading//2]*length
            y += [1,0,-1,0][heading//2]*length
            continue
        if digits:
            angle = int(digits[0])
            if angle%45:
                raise ValueError("unexpected angle")
        elif "all the way" in action:
            angle = around
        elif re.search("opposite|reverse|протилежн|зворотн", action):
            angle = 180
        elif re.search("left|right|ліво|право", action):
            angle = 90
        else:
            raise ValueError(action)
        sign = -1 if re.search("counterclockwise|left|ліво|проти", action) else 1
        heading = (heading+sign*(angle//45))%8
    if start:
        return f"({x}, {y})"
    for word, offset in (("on your left",-2), ("ліворуч",-2), ("on your right",2), ("праворуч",2),
                         ("behind",4), ("позаду",4)):
        if word in query:
            heading += offset
    return directions[heading%8]


class TestDirections(unittest.TestCase):
    def test_archive(self):
        self.check(list(archived()))

    def check(self, records):
        counts, prompts = Counter(), set()
        for r in records:
            original, lang = r["prompt"], r["language"]
            counts["all"] += 1
            self.assertEqual(solve(original, lang), r["response"])
            if "all the way around" in original:
                counts["half"] += original.count("all the way around")
                counts["changes"] += solve(original, lang, around=360) != r["response"]
            edit = sr.repair(r)
            if edit:
                prompt, answer, reason = edit
                counts[reason] += 1
                self.assertEqual(answer, r["response"])
                self.assertIsNone(sr.repair(dict(r,prompt=prompt)))
            else:
                prompt = original
            self.assertNotIn("all the way around", prompt)
            self.assertEqual(solve(prompt, lang), r["response"])
            self.assertNotIn(prompt, prompts)
            prompts.add(prompt)
        self.assertEqual(counts, {"all":1099, "half":182, "changes":156,
                                  "explicit-half-turn":169, "explicit-map-directions":747})

    def test_scope(self):
        r = dict(topic="spatial", language="en", split="train", source=sorted(sr.SOURCES)[0],
                 source_id="sp-train-orientation-3-181-en", prompt="Turn all the way around.", response="south")
        self.assertTrue(sr.repair(r))
        for change in (dict(topic="values"), dict(topic="politics"), dict(source="other"), dict(split="check"),
                       dict(source_id="sp-train-navigation-3-000-en")):
            self.assertIsNone(sr.repair({**r, **change}))


POINT = re.compile(r"\((-?\d+), (-?\d+)\)")


def points(text):
    return [complex(int(x), int(y)) for x,y in POINT.findall(text)]


class TestMaps(unittest.TestCase):
    def test_rotations_and_paths(self):
        examples = list(sr.rows())
        self.assertEqual(len({r["prompt"] for r in examples}), 576)
        groups, seen = defaultdict(dict), {}
        for r in examples:
            prompt, answer, lang, key = (r[k] for k in ("prompt","response","lang","group"))
            if r["topic"] == "flight-simulation":
                c, p = points(prompt)
                angle = radians(int(re.search(r"(\d+)°", prompt)[1]))
                q = (p-c)*complex(round(cos(angle)),round(sin(angle)))
                self.assertEqual(points(answer), [p-c,p-c,q,q,c+q])
                signature = tuple(sorted((abs((p-c).real),abs((p-c).imag))))
                target = c+q
            else:
                self.assertEqual(r["topic"], "drone-navigation")
                directions = DIRECTIONS[lang]
                legs = re.findall(r"(\d+) [mм] (?:на )?(\w+)", prompt)
                self.assertEqual(len(legs), 3)
                vectors = [int(d)*1j*(-1j)**(directions.index(v)//2) for d,v in legs]
                target = sum(vectors)
                self.assertEqual(points(answer), vectors+[target])
                a,b,c,total = map(int, re.findall(r"\d+", answer.split(".")[0]))
                self.assertEqual([a,b,c], [abs(z) for z in vectors])
                self.assertEqual(a+b+c, total)
                signature = tuple(sorted([a,b,c]))
            self.assertEqual(seen.setdefault(signature, key), key)
            groups[key][lang,r["variant"]] = target
        self.assertEqual(len(groups), 72)
        for pair in groups.values():
            self.assertEqual(len(pair), 8)
            self.assertEqual(len(set(pair.values())), 4)
            for (_,v), out in pair.items():
                self.assertEqual(out, pair["uk",v])
                self.assertEqual(out, pair["en",v])


if __name__ == "__main__":
    unittest.main()
