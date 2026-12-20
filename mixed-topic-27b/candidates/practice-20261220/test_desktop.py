"""Check each displayed task with an independent path or relative-offset calculation."""

from collections import defaultdict
from posixpath import dirname, join, normpath
import re
import unittest

import desktop


def offsets(cell, expression):
    col, row = cell[0], int(cell[1:])
    x, ref, y, num = re.fullmatch(r"=(\$?)([A-Z])(\$?)(\d+)\*2", expression).groups()
    return x, ref if x else ord(ref) - ord(col), y, num if y else int(num)-row


class TestDesktop(unittest.TestCase):
    def test_groups(self):
        rows = list(desktop.rows())
        self.assertEqual(len({r["prompt"].casefold() for r in rows}), 192)
        groups = defaultdict(list)
        for row in rows:
            groups[row["group"]].append(row)
        self.assertEqual(len(groups), 24)
        for group in groups.values():
            for lang in ("en", "uk"):
                items = [r for r in group if r["lang"] == lang]
                self.assertEqual(len({r["variant"] for r in items}), 4)
                self.assertEqual(len({r["response"].split("`")[1] for r in items}), 4)

    def test_file_resolution(self):
        for row in desktop.rows():
            if row["family"] != "physical-path":
                continue
            folder, *names, desk, alias, target, request = re.findall(r"`([^`]+)`", row["prompt"])
            files = dict(zip(names, re.findall(r"\((\d+)\)", row["prompt"]), strict=True))
            first, rest = request.split("/", 1)
            self.assertEqual(first, alias)
            physical = normpath(join(desk, target, rest))
            self.assertNotEqual(physical, normpath(join(desk, request)))
            self.assertEqual(dirname(desk), dirname(folder))
            size = files[physical.removeprefix(folder + "/")]
            self.assertTrue(row["response"].startswith(f"`{physical}` {size} "))

    def test_formula_offsets(self):
        for row in desktop.rows():
            if row["family"] != "formula-copy":
                continue
            text = row["prompt"]
            formula = text.split("`")[1]
            src, dst = re.findall(r"\b[A-Z]\d+\b", text.replace(formula, ""))
            self.assertEqual(offsets(src, formula), offsets(dst, row["response"].split("`")[1]))


if __name__ == "__main__":
    unittest.main()
