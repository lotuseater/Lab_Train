"""Check changed FLD text against pinned releases and solve new rules from their text."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import gzip
import io
import json
import re
import unittest
import unicodedata

import logic_review as logic

HERE = Path(__file__).resolve().parent


def archive():
    parts = sorted((HERE.parent / "all-topics-20261215/release").glob("train.jsonl.gz.part*"))
    with gzip.open(io.BytesIO(b"".join(p.read_bytes() for p in parts))) as f:
        for line in f:
            if b'"source_id":"fld-' in line:
                yield json.loads(line)


def normalize(s):
    return sha256(" ".join(unicodedata.normalize("NFKC", s).casefold().split()).encode()).digest()


def grammar(s):
    for verb in ("occur", "happen", "take"):
        end = " place" if verb == "take" else ""
        s = re.sub(r"\bdoes not "+verb+"s"+end+r"\b", "does not "+verb+end, s)
    return s


def problem(p):
    return grammar(p.split("$facts$ = ")[1].split(" ; $proof$ = ")[0])


class Legacy(unittest.TestCase):
    def test_archive(self):
        path = HERE.parents[2]/"reasoning-worked-v2/rows-00000.jsonl.gz"
        with gzip.open(path) as f:
            dev = [r for r in map(json.loads, f) if r["split"] != "train" and "$facts$ = " in r["prompt"]]
        self.assertEqual(len(dev), 98)
        blocked = {normalize(problem(r["prompt"])) for r in dev}
        excluded = {r["pack_row_id"] for r in dev}
        seen = set()
        counts = Counter()
        modes = defaultdict(set)
        for r in archive():
            if r["id"] in excluded:
                continue
            p, a, why = logic.repair(r)
            src = r["prompt"]
            original = r["response"]
            counts[why] += 1
            counts["grammar"] += int(src != grammar(src))
            counts["replies"] += int(a != original)
            counts["suffix"] += int("You can take shortcuts" in src)
            header, task = p.split("\nFacts\n")
            body = task.replace("\nHypothesis\n", " ; $hypothesis$ = ")
            self.assertEqual(body, problem(src))
            self.assertEqual(a, grammar(original))
            self.assertEqual(a.split()[-1], original.split()[-1])
            self.assertNotIn("You can take shortcuts", p)
            self.assertNotIn(normalize(body), blocked)
            self.assertNotIn(normalize(body), seen)
            seen.add(normalize(body))
            self.assertIsNone(logic.repair(dict(r, prompt=p)))
            proof = "Let's " in src.split("$facts$ = ")[0]
            verdict = a.split()[-1]
            modes[header].add(verdict)
            self.assertEqual(proof, why == "fld-proof-format")
            self.assertEqual(proof, "only __UNKNOWN__" in header)
            if proof and verdict != "__UNKNOWN__":
                self.assertTrue(a.endswith("-> hypothesis; "+verdict))
            else:
                self.assertEqual(a, verdict)
        self.assertEqual(counts, {"fld-proof-format":6933, "fld-marker-format":6969,
                                  "grammar":4250, "replies":146, "suffix":191})
        self.assertEqual(len(modes), 9)
        for labels in modes.values():
            self.assertEqual(labels, {"__PROVED__", "__DISPROVED__", "__UNKNOWN__"})

    def test_scope(self):
        r = next(archive())
        for x in (dict(topic="values"), dict(topic="politics"), dict(split="check"),
                  dict(author="other"), dict(source_id="other"), dict(language="uk")):
            self.assertIsNone(logic.repair(dict(r, **x)))


class Rules(unittest.TestCase):
    def check_row(self, row):
        _, *rules, question = row["prompt"].splitlines()
        self.assertEqual(len(rules), 8)
        goal, bit = re.search(r"([A-E])=([01])", question).groups()
        clauses = []
        for i, line in enumerate(rules, 1):
            num, clause = line.split(". ")
            self.assertEqual(int(num), i)
            terms = [tuple(term.split("=")) for term in clause.split(" ∨ ")]
            self.assertEqual(len(dict(terms)), len(terms))
            clauses.append(terms)
        legal, extras = [], {}
        for bits in product("01", repeat=5):
            model = dict(zip("ABCDE", bits))
            bad = [i for i,c in enumerate(clauses, 1) if not any(model[k] == b for k,b in c)]
            if not bad:
                legal.append("".join(bits))
            elif len(bad) == 1:
                extras.setdefault(bad[0], []).append("".join(bits))
        self.assertIn(len(legal), (3,4,5))
        def label(models):
            values = {s["ABCDE".index(goal)] == bit for s in models}
            return "__UNKNOWN__" if len(values) == 2 else "__PROVED__" if True in values else "__DISPROVED__"
        expected = label(legal)
        text = row["response"]
        shown = re.findall(r"\b[01]{5}\b", text.split(". ")[0])
        self.assertEqual(shown, legal)
        count = sum(s["ABCDE".index(goal)] == bit for s in legal)
        self.assertIn(f"{count}/{len(legal)}.", text)
        self.assertEqual(text.split()[-1], expected)
        witnesses = re.findall(r"(\d+) → ([01]{5})", text)
        changed = [k for k,v in extras.items() if label(legal+v) != expected]
        self.assertCountEqual([int(k) for k,_ in witnesses], changed)
        for rule, word in witnesses:
            self.assertIn(word, extras[int(rule)])
            self.assertNotEqual(label(legal+[word]), expected)
        return tuple(rules), goal, bit, expected

    def test_all_cases(self):
        rows = list(logic.rows())
        self.assertEqual(len({normalize(r["prompt"]) for r in rows}), 1080)
        groups = defaultdict(dict)
        for row in rows:
            groups[row["group"]][row["variant"], row["lang"]] = self.check_row(row)
        self.assertEqual(len(groups), 90)
        shapes = set()
        for panel in groups.values():
            self.assertEqual(len(panel), 12)
            self.assertEqual(len({r for r,_,_,_ in panel.values()}), 1)
            for (k, lang), data in panel.items():
                self.assertEqual(panel[k, "en"], data)
            self.assertEqual(Counter(v[-1] for v in panel.values()),
                             {"__UNKNOWN__":4,"__DISPROVED__":4,"__PROVED__":4})
            rules = next(iter(panel.values()))[0]
            clauses = [set(re.findall(r"([A-E])=([01])", line)) for line in rules]
            # Pairwise common variable counts and agreements survive all variable renamings,
            # sign reversals, and rule/term reorderings.
            shapes.add(tuple(sorted(tuple(sorted((len(a & b),sum(k in dict(b) for k,_ in a))
                                                 for b in clauses)) for a in clauses)))
        self.assertEqual(len(shapes), 90)

    def test_bad_witness(self):
        row = next(r for r in logic.rows() if " → " in r["response"])
        with self.assertRaises(AssertionError):
            self.check_row(dict(row, response=row["response"].replace(" → ", " ~ ")))


if __name__ == "__main__":
    unittest.main()
