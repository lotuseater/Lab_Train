"""Reconstruct each question from rendered text and exercise the source guards."""
from collections import Counter, defaultdict
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import re
import unittest

import context_tasks as ct


class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = list(ct.rows())

    def examples(self, family):
        return [x for x in self.items if x["family"] == family]

    def test_membership(self):
        prompts = {" ".join(r["prompt"].casefold().split()) for r in self.items}
        self.assertEqual(len(prompts), len(self.items))
        self.assertEqual(len(self.items), 528)
        self.assertEqual(self.items, list(ct.rows()))
        groups = defaultdict(set)
        for r in self.items:
            groups[r["group"],r["variant"]].add(r["lang"])
        self.assertEqual(len(groups), 264)
        self.assertEqual(len({g for g, _ in groups}), 72)
        self.assertTrue(all(x == {"en","uk"} for x in groups.values()))

    def test_bounds(self):
        groups, twins = defaultdict(set), {}
        for row in self.examples("survey-bounds"):
            n, count, yes, threshold = map(int, re.findall(r"\d+", row["prompt"]))
            self.assertTrue(0 < yes < count < n)
            possible = [yes+k for k in range(n-count+1)]
            verdicts = {x >= threshold for x in possible}
            en, uk = (("Unresolved", "Даних недостатньо") if len(verdicts)>1 else
                      ("Supported", "Підтверджують") if True in verdicts else
                      ("Contradicted", "Спростовують"))
            group = row["group"]
            groups[group].add((n, count, threshold, en))
            key = (group, row["variant"])
            vals = (n, count, yes, threshold)
            self.assertEqual(twins.setdefault(key, vals), vals)
            self.assertEqual(row["response"].split(".",1)[0], uk if row["lang"]=="uk" else en)
            numbers = list(map(int, re.findall(r"\d+", row["response"])))
            self.assertEqual(numbers, [n, count, n-count] + [min(possible), max(possible)]*2)
        self.assertEqual(len(groups), 24)
        for cases in groups.values():
            self.assertEqual(len({row[:3] for row in cases}), 1)
            self.assertEqual(len({row[3] for row in cases}), 3)

    def test_drafts(self):
        groups = defaultdict(Counter)
        order = Counter()
        for r in self.examples("draft-scope"):
            task, payload = r["prompt"].splitlines()
            target = re.search(r"(?:only draft|лише чернетку) (A|B)", task)[1]
            drafts = json.loads(payload)
            order[list(drafts).index(target)] += 1
            given = drafts[target]
            required = set(re.search(r"reserve\((.*?)\)", task)[1].split(", "))
            missing = required - given.keys()
            field = next(iter(missing), "complete")
            groups[r["group"]][field] += 1
            other = drafts["B" if target == "A" else "A"]
            if not missing:
                self.assertEqual(json.loads(r["response"]), given)
                self.assertNotEqual(json.loads(r["response"]), other)
            else:
                self.assertIn(field, other)
                self.assertEqual(len(missing), 1)
                self.assertEqual(r["response"].count("?"), 1)
                phrase = {"room":r"Which room|Який зал", "start":r"What time|На котру годину",
                          "duration_minutes":r"How many minutes|На скільки хвилин"}[field]
                self.assertRegex(r["response"], "^("+phrase+")")
        self.assertEqual(set(order), {0,1})
        self.assertEqual(len(groups), 24)
        for each in groups.values():
            self.assertEqual(each, {"room":2,"start":2,"duration_minutes":2,"complete":2})

    def test_class_metrics(self):
        groups, matrices, undefined = defaultdict(set), {}, set()
        for row in self.examples("class-metrics"):
            task, header, first, second = row["prompt"].splitlines()
            positive = re.search(r"(?:клас — |class is )([AB])", task)[1]
            examples = []
            for line in (first, second):
                actual, *numbers = line.split()
                for predicted, count in zip(header.split(), map(int, numbers), strict=True):
                    examples.extend([(actual,predicted)]*count)
            actual = {j for j, pair in enumerate(examples) if pair[0]==positive}
            predicted = {j for j, pair in enumerate(examples) if pair[1]==positive}
            hits = len(actual & predicted)
            answers = row["response"].strip(".").split(". ")
            self.assertEqual(len(answers), 4)
            tp, fp, fn = map(int, re.findall(r"\d+", answers[0]))
            self.assertEqual((tp,fp,fn), (hits, len(predicted-actual), len(actual-predicted)))
            # F1 equals the set Dice score, including defined zero when one set is empty.
            expected = [(hits,len(predicted)), (hits,len(actual)), (2*hits,len(actual)+len(predicted))]
            for name, (num, den), field in zip(("Precision","Recall","F1"), expected, answers[1:], strict=True):
                key, *values = field.split(" = ")
                self.assertEqual(key, name)
                if not den:
                    undefined.add(name)
                    self.assertEqual(values, ["не визначено" if row["lang"]=="uk" else "undefined"])
                else:
                    self.assertEqual(values[0], f"{num}/{den}")
                    self.assertEqual(values[-1], str(Fraction(num,den)))
            a,b,c,d = map(int, re.findall(r"\d+",first+second))
            total = a+b+c+d
            canonical = tuple(Fraction(x,total) for x in min((a,b,c,d),(d,c,b,a)))
            self.assertEqual(matrices.setdefault(canonical, row["group"]), row["group"])
            groups[row["group"]].add((positive,d%2,row["lang"]))
        self.assertEqual(undefined, {"Precision","Recall","F1"})
        self.assertEqual(len(groups), 24)
        self.assertTrue(all(len(g)==8 for g in groups.values()))

    def test_originals(self):
        path = Path(__file__).resolve().parents[1]/"all-topics-20261215"/"skills.py"
        spec = importlib.util.spec_from_file_location("legacy_skills", path)
        origin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(origin)
        for topic, k, limit in (("planning",3,60), ("english-evidence",4,120)):
            for i in range(limit):
                prompt, answer = origin.make(topic,k,i,False)
                row = dict(language="en",topic=topic,source="skills.py",split="train",
                           source_id=origin.pack(topic,k,i,False),prompt=prompt,response=answer)
                p,a,reason = ct.repair(row)
                if topic == "planning":
                    hh, mm = map(int,p.split("than ")[1][:5].split(":"))
                    start = 60*hh+mm
                    short,pause,duration = map(int,re.findall(r"(\d+)[- ]minute",p))
                    busy = set(range(start+short,start+short+pause))
                    earliest = next(t for t in range(start,18*60-duration+1)
                                    if busy.isdisjoint(range(t,t+duration)))
                    slots = [int(x)*60+int(y) for x,y in re.findall(r"(\d+):(\d+)",a)]
                    self.assertEqual(slots, [earliest, earliest+duration])
                    self.assertEqual(a,answer)
                    self.assertIn("immediately", p)
                else:
                    self.assertEqual(p,prompt)
                    n,yes = map(int,re.findall(r"\d+",p))
                    self.assertEqual(list(map(int,re.findall(r"\d+",a))), [yes,n-yes])
                    self.assertTrue(a.startswith("No."))
                    self.assertNotIn("reported",a)
                self.assertIsNone(ct.repair(dict(row,prompt=p,response=a)))
                for edit in (dict(split="check"),dict(topic="values"),dict(topic="politics"),
                             dict(source="another"),dict(language="uk"),dict(source_id="elsewhere")):
                    self.assertIsNone(ct.repair(dict(row, **edit)))


if __name__ == "__main__":
    unittest.main()
