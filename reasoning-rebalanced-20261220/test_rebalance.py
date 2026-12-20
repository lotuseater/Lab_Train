"""Independent controls for the specialist bank and rendered joint evidence tasks."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import tempfile
import unittest

import rebalance as r
import evidence


def recount(text):
    lines = text.splitlines()
    _, _, *rules, question = lines
    table = {}
    for rule in rules:
        var, condition, n = rule.split(" | ")
        if (var, condition) in table or not 0 <= int(n) <= 16:
            raise ValueError(rule)
        table[var,condition] = int(n)
    if len(table) != 7:
        raise ValueError("incomplete")
    target, b, c = map(int, re.search(r"P\(A=(\d) \| B=(\d), C=(\d)\)", question).groups())
    prior = table["A","*"]
    counts = [0,0]
    factors = []
    for a in (0,1):
        sets = []
        for desired, limit in ((a, prior), (b, table["B",f"A={a}"]), (c,table["C",f"A={a},B={b}"])):
            sets.append([k for k in range(1,17) if (k <= limit) == desired])
        counts[a] = sum(1 for _ in product(*sets))
        factors.append(list(map(len,sets)))
    return counts, factors, target


class Evidence(unittest.TestCase):
    def check(self, row):
        counts, factors, target = recount(row["prompt"])
        first, second, *tail = row["answer"].splitlines()
        for a, line in enumerate((second,first)):
            self.assertEqual(list(map(int,re.findall(r"\d+",line))), [a,*factors[a],counts[a]])
        if not sum(counts):
            self.assertEqual(len(tail), 1)
            self.assertTrue(tail[0].endswith("undefined." if row["lang"]=="en" else "не визначена."))
            return "impossible", factors, None
        posterior = Fraction(counts[target], sum(counts))
        prior = Fraction(factors[target][0],16)
        a, b, c, d = tail
        self.assertEqual(a, f"P = {counts[target]}/({counts[1]} + {counts[0]}) = {posterior}")
        sign = "=" if posterior == prior else ">" if posterior > prior else "<"
        self.assertEqual(b.split(": ")[1],f"{posterior} {sign} {prior}")
        self.assertEqual(c, f"8P = {8*posterior}")
        n, rem = divmod(8*counts[target],sum(counts))
        self.assertEqual(d,str(n+int(rem*2 >= sum(counts))))
        return str(posterior) if posterior in (0,1) else sign, factors, posterior

    def test_all_panels(self):
        panels, seen, post = defaultdict(dict), {}, set()
        for row in evidence.rows():
            kind, factors, p = self.check(row)
            group = row["cluster"]
            # Ignore the names of both observed states and the orientation of A.
            key = tuple(sorted(tuple(f[:2]) for f in factors))
            self.assertEqual(seen.setdefault(key,group),group)
            self.assertEqual(factors[0][0]%2,1)
            self.assertNotIn((kind,row["lang"]),panels[group])
            panels[group][kind,row["lang"]] = row
            if kind in ("<",">") and row["lang"] == "en":
                self.assertNotIn(min(p,1-p),post)
                post.add(min(p,1-p))
        self.assertEqual(len(panels),120)
        self.assertEqual(len(post),240)
        for group in panels.values():
            self.assertEqual(len({x["split"] for x in group.values()}),1)
            for kind in ("<","=",">","0","1","impossible"):
                en, uk = group[kind,"en"], group[kind,"uk"]
                self.assertEqual(en["prompt"].splitlines()[2:-1],uk["prompt"].splitlines()[2:-1])
                self.assertEqual(self.check(en),self.check(uk))
            lines = [x["prompt"].splitlines() for x in group.values()]
            for i in (2,3,4):
                self.assertEqual(len({x[i] for x in lines}),1)
            self.assertEqual(len({x[-1] for x in lines}),2)

    def test_bad_response(self):
        row = next(x for x in evidence.rows() if "8P =" in x["answer"])
        with self.assertRaises(AssertionError):
            self.check(dict(row, answer=row["answer"][:-1]+"9"))


class Selection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name)/"replayed"
        cls.report = r.run(cls.out)

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            r.run(self.out)

    def test_banks(self):
        data = (self.out/"bank/rows-00000.jsonl").read_bytes()
        self.assertEqual(sha256(data).hexdigest(), self.report["bank"]["sha256"]["rows-00000.jsonl"])
        records = [json.loads(line) for line in data.splitlines()]
        self.assertEqual(Counter(x["split"] for x in records), {"train":34414,"dev-select":1200,"dev-unseen":413})
        source, _ = r.worked.load()
        self.assertEqual([x for x in records if x["split"]!="train"],[x for x in source if x["split"]!="train"])
        log = list(map(json.loads,(self.out/"excluded.jsonl").read_bytes().splitlines()))
        self.assertEqual(Counter(x["reason"] for x in log), {"binary-recoding":179,"same-cluster":1})
        self.assertFalse({x["cluster"] for x in log} & {x["cluster"] for x in records})
        original = {x["id"]:x for x in source}
        for row in records:
            if not row.get("revised_from"):
                continue
            old = original[row.get("parent_id",row["revised_from"])]
            self.assertEqual(row["cluster"], old["cluster"])
            self.assertEqual(row["question_sha256"],r.worked.prompt_hash(row["prompt"]))
            if row["family"] == "fld":
                self.assertEqual(row["answer"].split()[-1],old["answer"].split()[-1])
                self.assertEqual(re.findall(r"(?:fact|int|assump)\d+", row["answer"]),
                                 re.findall(r"(?:fact|int|assump)\d+", old["answer"]))
                self.assertFalse(r.VERB.search(row["prompt"]+row["answer"]))
            else:
                self.assertEqual(row["family"],"sp-orientation")
                self.assertEqual(row["answer"],old["answer"])
                self.assertNotIn("all the way around",row["prompt"])
                intro, body, question = row["prompt"].split("\n\n")
                turns = body.splitlines()
                first, *trace, final = row["answer"].splitlines()
                compass = "north north-east east south-east south south-west west north-west".split()
                self.assertIn(" "+first+".",intro)
                heading = compass.index(first)
                if "lighthouse" in question:
                    side = trace.pop()
                    shift = next((d for name,d in (("behind",4),("on your right",2),("on your left",6))
                                  if name in question), 0)
                for line, step in zip(turns, trace, strict=True):
                    action = line.split(". ",1)[1].lower()
                    angle = re.search(r"\d+", action)
                    deg = int(angle[0]) if angle else 180 if re.search("reverse|opposite", action) else 90
                    self.assertEqual(deg%45,0)
                    sign = -1 if "left" in action or "counterclockwise" in action else 1
                    heading = (heading+sign*deg//45)%8
                    self.assertEqual(step.split(" -> ")[-1],compass[heading],action)
                if "lighthouse" in question:
                    heading = (heading+shift)%8
                    self.assertEqual(side,f"side cw{shift*45} -> {compass[heading]}")
                self.assertEqual(final,compass[heading])
        self.assertEqual(self.report["files"]["public.jsonl"]["rows"],288)

    def test_independent_reversals(self):
        # Canonicalize from the original node names. Flip signs while reading
        # each factor, without using the release's recoding or encoding routine.
        from itertools import permutations
        def signature(text):
            graph, tables, target, obs, keep = r.bayes.parse(text)
            def transform(names, flip):
                result = []
                for node in names:
                    indices = [names.index(n) for n in graph[node]]
                    axes = sorted(indices)
                    rates = []
                    for states in product((0,1),repeat=len(axes)):
                        old = dict(zip(axes,states))
                        bits = tuple(("lit","dark")[old[j]^flip[names[j]]] for j in indices)
                        w = tables[node][bits]
                        rates.append(8-w if flip[node] else w)
                    role = ((obs[node]=="dark") ^ flip[node]) if node in obs else 2
                    result.append((int(role),tuple(axes),tuple(rates)))
                return tuple(result)
            return min(transform((target,)+tail,dict(zip(keep,bits)))
                       for tail in permutations(keep-{target}) for bits in product((0,1),repeat=len(keep)))
        by_split = defaultdict(set)
        with (self.out/"bank/rows-00000.jsonl").open() as f:
            for line in f:
                if r.bayes.WRITER not in line:
                    continue
                row = json.loads(line)
                by_split[row["split"]=="train"].add(signature(row["prompt"]))
        self.assertEqual(len(by_split[False]),63)
        self.assertFalse(by_split[False] & by_split[True])


if __name__ == "__main__":
    unittest.main()
