"""Score raw retry-arm completions on the frozen #330 held panel."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from panel import parse, read, score

KEY_SHA256 = "bfedf3c9bedcc9a8c6538606f2694e687ad79d5b64c867eb9b55e7b72fd9f3a7"
MARKERS = {
    "en": ("Trial", "Check", "Retry", "Use", "First step"),
    "uk": ("Спроба", "Перевірка", "Виправлення", "Беріть", "Перший крок"),
}
EQUATION = re.compile(r"(\d+)\s*([*+\-])\s*(\d+)\s*=\s*(\d+)")


def obsolete_notices(row, sources):
    """Return differing values of predecessors superseded at both cutoffs."""
    records = {notice["id"]: notice for notice in row["statements"]}
    obsolete = defaultdict(dict)
    for change in row["changes"]:
        notice = records[change["id"]]
        if notice["observed"] > row["observed"] or notice["start"] > row["effective"]:
            continue
        prior = records[change["supersedes"]]
        field = prior["field"]
        current = sources[field]
        if prior["id"] not in current["support"] and prior["value"] != current["value"]:
            obsolete[field][prior["id"]] = prior["value"]
    return obsolete


def inspect_completion(row, raw):
    trial, check, retry, use, first_step = MARKERS[row["language"]]
    lines = raw.strip().splitlines()
    sources = {step["id"]: step for step in row["worked"] if "support" in step}
    obsolete = obsolete_notices(row, sources)
    marker_lines = {f"{check}.", f"{retry}."}
    tally = Counter(rows=1, retries=lines.count(f"{retry}."))

    def assignment(prefix, line):
        return re.fullmatch(rf"{prefix}: ([RNXDB]) = (\d+)(?: \[([A-Z]+\d+)\])?\.", line)

    def stale(field, value):
        return value in obsolete[field].values()

    # An explicit retry retracts only its adjacent stale trial and only when
    # the offered replacement supplies the current value and a valid notice.
    for index, line in enumerate(lines):
        attempt = assignment(trial, line)
        match = attempt or assignment(use, line)
        if not match:
            continue
        field, number, _ = match.groups()
        if not stale(field, int(number)):
            continue
        replacement = None
        if attempt and index + 2 < len(lines) and lines[index + 1] == f"{retry}.":
            replacement = assignment(use, lines[index + 2])
        recovered = (
            replacement is not None
            and replacement[1] == field
            and int(replacement[2]) == sources[field]["value"]
            and replacement[3] in sources[field]["support"]
        )
        tally["stale_explicit_retracted" if recovered else "stale_explicit_unresolved"] += 1

    offset = 0
    if len(lines) >= 3:
        a = assignment(trial, lines[0])
        b = assignment(use, lines[2])
        if a and b and a[1] == b[1] == "X" and lines[1] in marker_lines:
            offset = 3
            tally["value_trace_blocks"] += 1
    block = lines[offset:offset + 3]
    first_line = re.compile(rf"{first_step}: ({EQUATION.pattern})\.")
    if (len(block) == 3
            and re.fullmatch(rf"{trial}: [PQTV] = [RNXDBPQTV] [*+\-] [RNXDBPQTV]\.", block[0])
            and block[1] in marker_lines
            and (first_equation := first_line.fullmatch(block[2]))):
        offset += 3
        tally["order_trace_blocks"] += 1
        tally["order_retry_markers"] += block[1] == f"{retry}."
        tally["first_step_exact"] += first_equation[1] == row["equations"][0]

    operations = [step for step in row["worked"] if "inputs" in step]
    body = "\n".join(lines[offset:])
    equations, evidence, _ = parse(body, row["language"], len(operations))
    # Measure the final body even when an extra preamble prevents a strict
    # score. Recognize it only at the expected trailing support/answer boundary.
    if equations is None:
        suffix = "\n".join(lines[-len(operations) - 2:])
        candidate, suffix_evidence, suffix_answer = parse(suffix, row["language"], len(operations))
        if suffix_evidence is not None or suffix_answer is not None:
            equations = candidate
            evidence = suffix_evidence
            tally["diagnostic_suffix_only"] += 1
        else:
            equations = []
            for line in lines[offset:offset + len(operations)]:
                if not EQUATION.fullmatch(line):
                    break
                equations.append(line)
            tally["diagnostic_partial_body"] += bool(equations)

    tally["stale_support_ids"] = len(set(evidence or ()).intersection(
        notice_id for previous in obsolete.values() for notice_id in previous))
    for index, step in enumerate(operations):
        equation = EQUATION.fullmatch(equations[index]) if equations and index < len(equations) else None
        tally["equations_parsed"] += equation is not None
        tally["operator_total"] += 1
        tally["derived_total"] += 1
        tally["operator_correct"] += bool(equation and equation[2] == step["operator"])
        tally["derived_correct"] += bool(equation and int(equation[4]) == step["value"])
        for field, slot in zip(step["inputs"], (1, 3)):
            if field not in sources:
                continue
            value = int(equation[slot]) if equation else None
            kind = "copied" if sources[field]["kind"] == "copied" else "default"
            tally[f"{kind}_total"] += 1
            tally[f"{kind}_correct"] += value == sources[field]["value"]
            tally["stale_body_operands"] += value is not None and stale(field, value)
    tally["rows_with_unresolved_stale"] = bool(
        tally["stale_explicit_unresolved"] or tally["stale_body_operands"] or tally["stale_support_ids"])
    return body, tally


def report(keys, predictions):
    official = score(keys, predictions)
    raw = {row["id"]: row["answer"] for row in predictions}
    extracted = []
    diagnostics = defaultdict(Counter)
    for row in keys:
        body, counts = inspect_completion(row, raw.get(row["id"], ""))
        counts["missing"] = row["id"] not in raw
        if not counts["missing"]:
            extracted.append({"id": row["id"], "answer": body})
        for group in ("all", f"language/{row['language']}", f"mode/{row['mode']}",
                      f"variant/{row['arm']}", f"steps/{len(row['equations'])}"):
            diagnostics[group].update(counts)
    return {
        "official_raw": official,
        "after_recognized_trace": score(keys, extracted),
        "diagnostics": diagnostics,
        "held_key_sha256": KEY_SHA256,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--key", type=Path, default=HERE.parent / "data/held-key.jsonl.gz")
    args = parser.parse_args()
    if hashlib.sha256(args.key.read_bytes()).hexdigest() != KEY_SHA256:
        parser.error("--key must be the frozen #330 held key")
    print(json.dumps(report(read(args.key), read(args.predictions)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
