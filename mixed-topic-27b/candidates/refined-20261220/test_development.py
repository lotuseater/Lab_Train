"""Execute only the original C++ and SQLite snippets declared in development.py."""

from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import unittest

import development


def _example(row):
    code = row["prompt"].split("\n```")[1].split("\n", 1)[1]
    answer = row["response"].split("\n", 1)[1]
    patch, output = answer.split("\n```\n")
    return code.replace("MISSING", patch), output.split("`")[1]


def _compile_and_run(source):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "examples"
        subprocess.run(["g++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-pedantic-errors",
                        "-D_GLIBCXX_DEBUG", "-pthread", "-x", "c++", "-", "-o", exe],
                       input=source, text=True, check=True, timeout=90)
        return subprocess.check_output([exe], text=True, timeout=10).splitlines()


class TestDevelopment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(development.rows())

    def test_pairs(self):
        self.assertEqual(Counter(r["topic"] for r in self.rows), {"cpp": 200, "software-engineering": 192})
        self.assertEqual(len({r["prompt"].casefold() for r in self.rows}), len(self.rows))
        pairs = defaultdict(dict)
        groups = defaultdict(dict)
        for r in self.rows:
            self.assertEqual(r["prompt"].split("\n```")[1].count("MISSING"), 1)
            example = _example(r)
            pairs[r["group"], r["variant"]][r["lang"]] = example
            groups[r["group"]][r["variant"]] = example[1]
        self.assertEqual(len(pairs), 196)
        for pair in pairs.values():
            self.assertEqual(pair["en"], pair["uk"])
        self.assertEqual(len(groups), 49)
        for key, group in groups.items():
            self.assertEqual(len(group), 4)
            if key.startswith("sql-"):
                self.assertEqual(len(set(group.values())), 4)
            else:
                for order in ("greater", "less"):
                    self.assertEqual(int(group[order+"-1"].split()[-1]), 0)
                    count = int(group[order+"-0"].split()[-1])
                    self.assertEqual(count == 0, key == "subrange-bounds-24")

    def test_sqlite(self):
        with closing(sqlite3.connect(":memory:")) as db:
            for row in self.rows:
                if row["topic"] == "software-engineering":
                    code, expected = _example(row)
                    actual = db.execute(code).fetchall()
                    self.assertEqual(", ".join(f"({k}, {n}, {t})" for k, n, t in actual), expected)

    def test_cpp(self):
        # Compile each distinct program once. The translation test checks byte identity.
        units, calls, outputs = [], [], []
        for row in self.rows:
            if row["lang"] == "en" and row["topic"] == "cpp":
                code, output = _example(row)
                name = "example" + str(len(units))
                units.append(code.replace("int main()", f"void {name}()"))
                calls.append(f"{name}(); std::cout << '\\n';")
                outputs.append(output)
        source = "\n".join(units + ["int main() {", *calls, "}"])
        self.assertEqual(_compile_and_run(source), outputs)

    def test_replacements(self):
        self.assertEqual(development._FIXES.keys(), development._DIGESTS.keys())
        self.assertEqual(len(development._FIXES), 17)
        self.assertIsNone(development.repair({"topic": "unrelated"}))
        self.assertIsNone(development.repair(dict(
            topic="cpp", language="en", source="data/ft/code-v2/train/concepts.jsonl",
            split="train", source_id="con-c-rule-of-zero-8", prompt="changed", response="changed")))
        # Keep the independently authored replacement snippets in separate namespaces.
        blocks = ["#include <cassert>"]
        for key, (_, _, code) in development._FIXES.items():
            includes = re.findall(r"^#include .*", code, re.M)
            blocks.extend(includes)
            blocks.extend(["namespace " + key.replace("-", "_") + " {",
                           re.sub(r"^#include .*", "", code, flags=re.M), "}"])
        blocks.append("""
int main() {
    using namespace bounded_resources_18;
    std::promise<void> p;
    auto f = p.get_future();
    assert(poll(f) == std::future_status::timeout);
    p.set_value();
    assert(poll(f) == std::future_status::ready);
    f.get();
    using namespace bounded_resources_9;
    assert(remaining(Clock::now()) == Clock::duration::zero());
    bounded_resources_6::Limiter limit;
    for (int i=0; i<8; ++i) {
        bool called = false;
        try {
            bool acquired = limit.try_once([&] { called = true; throw 4; });
            assert(!acquired);
        } catch (int e) { assert(called && e == 4); }
    }
    assert(const_correctness_5::read_score({5}) == 5);
    assert(const_correctness_10::read({8}) == 8);
    assert(const_correctness_11::count_reads() == 1);
    assert(error_handling_19::checked_value(-2) == 0);
    assert(error_handling_19::checked_value(4) == 4);
    rule_of_zero_11::Selection a{{3, 7}, 1};
    auto b = a;
    a.values[1] = 9;
    assert(b.selected() == 7);
    assert(rule_of_zero_7::example() == 5);
    using namespace shared_weak_ptr_8;
    auto point = std::make_shared<Point>(1, 1);
    std::weak_ptr<Point> observer = point;
    assert(on_diagonal(observer));
    point.reset();
    assert(!on_diagonal(observer));
    auto owner = std::make_unique<int>(2);
    assert(!unique_ptr_14::take_if(owner, false));
    assert(owner && *owner == 2);
    auto accepted = unique_ptr_14::take_if(owner, true);
    assert(!owner && *accepted == 2);
}""")
        self.assertEqual(_compile_and_run("\n".join(blocks)), [])


if __name__ == "__main__":
    unittest.main()
