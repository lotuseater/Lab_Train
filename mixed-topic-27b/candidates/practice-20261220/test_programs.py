"""Run only the in-module synthetic programs. No corpus or model output is loaded."""

from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import programs


def example(row):
    fence = "sql" if row["topic"] == "software-engineering" else row["topic"]
    start = "```" + fence + "\n"
    code = row["prompt"].split(start)[1].removesuffix("\n```")
    answer = row["response"]
    if "MISSING" in code:
        patch, answer = answer.removeprefix(start).split("\n```\n")
        code = code.replace("MISSING", patch)
    output, explanation = re.fullmatch(r"`([^`]+)` (.+)", answer).groups()
    return code, output, explanation


class TestPrograms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(programs.rows())
        cls.cases = defaultdict(list)
        for row in cls.rows:
            if row["lang"] == "en":
                cls.cases[row["topic"]].append((row["family"], *example(row)))

    def test_coverage_and_translations(self):
        self.assertEqual(len(self.rows), 640)
        self.assertEqual(len({r["prompt"].casefold() for r in self.rows}), len(self.rows))
        self.assertEqual(Counter(r["topic"] for r in self.rows),
                         {"cpp": 288, "python": 224, "software-engineering": 128})
        pairs = defaultdict(dict)
        for row in self.rows:
            pairs[row["group"], row["variant"]][row["lang"]] = row
        self.assertEqual(len(pairs), 320)
        for translations in pairs.values():
            en, uk = [example(translations[lang]) for lang in ("en", "uk")]
            self.assertEqual(en[:2], uk[:2])
            self.assertRegex(uk[2], "[а-яіїє]")
            if translations["en"]["family"] == "run-heads":
                self.assertEqual(uk[2].split()[0], {"Yes.": "Так.", "No.": "Ні."}[en[2].split()[0]])

    def test_group_contrasts(self):
        by_group = defaultdict(dict)
        for r in self.rows:
            if r["lang"] == "en":
                by_group[r["group"]][r["variant"]] = example(r)[1]
        self.assertEqual(len(by_group), 76)
        for group, results in by_group.items():
            if group.startswith("signed-division"):
                self.assertEqual(len(results), 8)
                for sign in ("pp", "nn", "pn", "np"):
                    q, r = map(int, results["cpp-" + sign].split())
                    floor = int(results["python-" + sign].split()[0])
                    self.assertEqual(q - floor, int(sign in ("pn", "np") and r != 0))
            elif group.startswith("sql-null"):
                self.assertEqual(len(set(results.values())), 4)
            elif group.startswith("run-heads"):
                self.assertNotEqual(results["single"], results["repeated"])
            else:
                self.assertEqual(len(set(results.values())), 2)
                for variant in results:
                    if variant.startswith("cpp-"):
                        self.assertEqual(results[variant], results[variant.replace("cpp-", "python-")])

    def test_generated_python(self):
        cases = self.cases["python"]
        script = "\n".join(code for _, code, _, _ in cases)
        run = subprocess.run([sys.executable, "-I", "-S", "-B", "-"], input=script,
                             stdout=subprocess.PIPE, text=True, check=True, timeout=20)
        self.assertEqual(run.stdout.splitlines(), [out for _, _, out, _ in cases])

    def test_sqlite(self):
        with closing(sqlite3.connect(":memory:")) as db:
            for _, query, expected, _ in self.cases["software-engineering"]:
                self.assertEqual(", ".join(map(str, db.execute(query))), expected, query)

    def test_cpp20_and_reversed_guards(self):
        # Batch one translation unit. Rename main, preserving each exercise scope.
        source = ["#include <stdexcept>"]
        calls, expected = [], []
        for idx, (family, code, output, reason) in enumerate(self.cases["cpp"]):
            body = code.replace("int main()", f"void exercise{idx}()")
            source.append(body)
            calls.append(f"exercise{idx}(); std::cout << '\\n';")
            expected.append(output)
            if family == "run-heads":
                # Use checked access for the deliberately reversed condition.
                left, right = re.search(r"while \((j < .+) && (.+)\) \+\+j;", body).groups()
                self.assertEqual(right, "v[j] == v[i]")
                swapped = body.replace(f"{left} && {right}", f"v.at(j) == v.at(i) && {left}")
                source.append(swapped.replace(f"exercise{idx}", f"checked{idx}"))
                calls.append(f"try {{ checked{idx}(); }} catch (const std::out_of_range&) "
                             "{ std::cout << \"BOUNDS\"; } std::cout << '\\n';")
                expected.append("BOUNDS" if reason.startswith("Yes.") else output)
        source.extend(["int main() {", *calls, "}"])
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / "test"
            subprocess.run(["g++", "-std=c++20", "-pedantic-errors", "-Wall", "-Wextra",
                            "-Werror", "-D_GLIBCXX_ASSERTIONS", "-x", "c++", "-", "-o", binary],
                           input="\n".join(source), text=True, check=True, timeout=90)
            run = subprocess.run([binary], stdout=subprocess.PIPE, text=True, check=True, timeout=15)
        lines = [s.rstrip() for s in run.stdout.splitlines()]
        self.assertEqual(len(lines), len(expected))
        for actual, target in zip(lines, expected):
            if target == "BOUNDS":
                self.assertTrue(actual.endswith("BOUNDS"))
            else:
                self.assertEqual(actual, target)


if __name__ == "__main__":
    unittest.main()
