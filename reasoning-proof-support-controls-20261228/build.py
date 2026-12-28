"""Build matched proof/distractor and alternate-support contrasts."""

import argparse
from collections import Counter
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import re
import subprocess

HERE = Path(__file__).resolve().parent
ORACLE = HERE.parent / "reasoning-proof-panel-20261228/oracle.py"
SEED = 80824115
ARMS = ("proof_only", "plus4", "plus8", "alternate")
LANGUAGES = ("en", "uk")
DEPTHS = (2, 3, 4, 7, 8)
REPEATS = 8
LABELS = {"en": ("true", "false", "unknown"), "uk": ("істина", "хиба", "невідомо")}
VERDICTS = LABELS["en"]
# Each of the two appearances of a rule puts its condition on a different side.
TEMPLATES = {
    "en": {
        "head": "These are the archive's rules and the recorded labels for one sample. Apply only these rules.",
        "fact": "The sample has label {b}.",
        "positive": (
            "If the sample has label {a}, it has label {b}.",
            "The sample has label {b} whenever it has label {a}.",
        ),
        "negative": (
            "If the sample has label {a}, it cannot have label {b}.",
            "The sample cannot have label {b} whenever it has label {a}.",
        ),
        "query": "Does the sample have label {b}? Answer true, false or unknown.",
    },
    "uk": {
        "head": "Це правила архіву й зафіксовані позначки одного зразка. Застосовуйте лише ці правила.",
        "fact": "Зразок має позначку {b}.",
        "positive": (
            "Якщо зразок має позначку {a}, то він має позначку {b}.",
            "Зразок має позначку {b}, коли в нього є позначка {a}.",
        ),
        "negative": (
            "Якщо зразок має позначку {a}, то він не може мати позначки {b}.",
            "Зразок не може мати позначки {b}, коли в нього є позначка {a}.",
        ),
        "query": "Чи має зразок позначку {b}? Відповідайте «істина», «хиба» або «невідомо».",
    },
}


def match(template, text):
    pattern = re.sub(
        r"\\\{([ab])\\\}",
        lambda m: f"(?P<{m[1]}>[WYM][KLP][0-9]{{2}})",
        re.escape(template),
    )
    result = re.fullmatch(pattern, text)
    return result.groupdict() if result else None


def read_prompt(prompt, language):
    template = TEMPLATES[language]
    introduction, *lines, question = prompt.splitlines()
    goal = match(template["query"], question)
    if introduction != template["head"] or goal is None:
        raise ValueError("expected archive prompt boundaries")
    rows = []
    for line in lines:
        fact = match(template["fact"], line)
        if fact:
            rows.append((None, fact["b"], True))
            continue
        for form, polarity in (("positive", True), ("negative", False)):
            parsed = [m for text in template[form] if (m := match(text, line))]
            if parsed:
                a, b = parsed[0]["a"], parsed[0]["b"]
                rows.append((a, b, polarity))
                break
        else:
            raise ValueError(f"unknown archive sentence: {line}")
    return goal["b"], rows


def encode_logic(rows, goal):
    atoms = {goal: 1}
    facts, rules, by_line = [], [], []
    for a, b, positive in rows:
        literal = atoms.setdefault(b, len(atoms) + 1) * (1 if positive else -1)
        if a is None:
            facts.append(literal)
            by_line.append((None, literal))
        else:
            source = atoms.setdefault(a, len(atoms) + 1)
            rules.append(((source,), literal))
            by_line.append((source, literal))
    return facts, rules, by_line


def minimal_supports(edges, target):
    """Enumerate antichains of statement sets along the unary rule graph."""
    supports = {}
    for i, (source, literal) in enumerate(edges):
        if source is None:
            supports.setdefault(literal, set()).add(frozenset({i}))
    # The graph is acyclic by construction, but a fixpoint also handles
    # duplicate routes without expanding supersets.
    while True:
        changed = False
        for i, (source, literal) in enumerate(edges):
            if source is None or source not in supports:
                continue
            heads = supports.setdefault(literal, set())
            for tail in tuple(supports[source]):
                candidate = tail | {i}
                if any(known <= candidate for known in heads):
                    continue
                heads.difference_update({known for known in heads if candidate < known})
                heads.add(candidate)
                changed = True
        if not changed:
            return {tuple(sorted(support)) for support in supports.get(target, set())}


def formal_text(rows, goal):
    entries = []
    for a, b, positive in rows:
        if a is None:
            entries.append(f"r_fact(Ada, {b})")
        else:
            entries.append(f"{'r_if' if positive else 'r_ifnot'}({a}, {b})")
    return "; ".join([*entries, f"q_logic(Ada, {goal})"])


def worlds():
    spec = importlib.util.spec_from_file_location("support_exact_oracle", ORACLE)
    oracle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oracle)
    rng = random.Random(SEED)
    labels = [f"{a}{b}{n:02}" for a in "WYM" for b in "KLP" for n in range(11, 80)]
    conditions = list(product(DEPTHS, range(3), range(REPEATS)))
    rng.shuffle(conditions)
    for i, (depth, verdict, _) in enumerate(conditions):
        chosen_labels = rng.sample(labels, depth + 11)
        chain, rest = chosen_labels[: depth + 1], chosen_labels[depth + 1 :]
        detached, empty, branch, d0, d1, d2, d3, d4, d5, lure = rest
        goal = chain[-1]
        sign = (verdict == 0) if verdict != 2 else bool(rng.randrange(2))
        root = detached if verdict == 2 else chain[0]
        clauses = [(None, root, True)]
        clauses += [
            (a, b, True if k < depth - 1 else sign)
            for k, (a, b) in enumerate(zip(chain, chain[1:]))
        ]
        noise = [
            (None, d0, True),
            (d0, d1, True),
            (d1, d2, True),
            (d2, d3, True),
            (None, d4, True),
            (d4, d5, True),
            (empty, lure, True),
            (lure, goal, sign),
        ]
        alternate = [(chain[-3], branch, True), (branch, goal, sign)]
        all_rows = [*clauses, *noise, *alternate]
        order = rng.sample(range(len(all_rows)), len(all_rows))
        styles = [rng.randrange(2) for _ in all_rows]
        primary = set(range(len(clauses)))
        secondary = set(range(len(clauses) - 2)) | set(
            range(len(all_rows) - 2, len(all_rows))
        )
        by_arm = {
            "proof_only": primary,
            "plus4": primary | set(range(depth + 1, depth + 5)),
            "plus8": primary | set(range(depth + 1, depth + 9)),
            "alternate": primary
            | set(range(depth + 1, depth + 7))
            | set(range(len(all_rows) - 2, len(all_rows))),
        }
        world = hashlib.sha256(f"proof-support-world/{SEED}/{i}".encode()).hexdigest()
        for language, arm in product(LANGUAGES, ARMS):
            chosen = [k for k in order if k in by_arm[arm]]
            template = TEMPLATES[language]
            lines = []
            for k in chosen:
                a, b, positive = all_rows[k]
                if a is None:
                    lines.append(template["fact"].format(b=b))
                else:
                    lines.append(
                        template["positive" if positive else "negative"][
                            styles[k]
                        ].format(a=a, b=b)
                    )
            prompt = "\n".join(
                [template["head"], *lines, template["query"].format(b=goal)]
            )
            visible_goal, visible_rows = read_prompt(prompt, language)
            if visible_goal != goal or visible_rows != [all_rows[k] for k in chosen]:
                raise ValueError(
                    "rendered archive does not preserve statement semantics"
                )
            facts, rules, by_line = encode_logic(visible_rows, goal)
            oracle.audit(facts, rules, verdict, depth)
            supports = minimal_supports(by_line, 1 if sign else -1)
            original = tuple(i for i, line in enumerate(chosen) if line in primary)
            backup = tuple(i for i, line in enumerate(chosen) if line in secondary)
            expected = set() if verdict == 2 else {original}
            if verdict != 2 and arm == "alternate":
                expected.add(backup)
            if supports != expected:
                raise ValueError("unexpected minimal support set")
            ident = hashlib.sha256(("proof-support-row/" + prompt).encode()).hexdigest()
            yield (
                {"id": ident, "prompt": prompt},
                {
                    "id": ident,
                    "world_id": world,
                    "language": language,
                    "arm": arm,
                    "answer": LABELS[language][verdict],
                    "verdict": VERDICTS[verdict],
                    "scheduled_depth": depth,
                    "proof_depth": depth if verdict != 2 else None,
                    "statement_count": len(chosen),
                    "minimal_supports": sorted(supports),
                },
                formal_text(visible_rows, goal),
            )


def native_checks(entries, engine):
    """Certify each support and exclude every alternative using blocker probes."""
    calls = [(key["verdict"], formal) for _, key, formal in entries]
    for prompt, key, _ in entries:
        if key["language"] != "en" or not key["minimal_supports"]:
            continue
        goal, rows = read_prompt(prompt["prompt"], key["language"])
        supports = key["minimal_supports"]
        for support in supports:
            calls.append(
                (key["verdict"], formal_text([rows[i] for i in support], goal))
            )
        blockers = {frozenset(indices) for indices in product(*supports)}
        # The native engine requires a fact about the queried subject. A
        # fresh, unused marker preserves that precondition after deleting roots.
        dummy = (None, "Auxiliary", True)
        for removal in blockers:
            remaining = [row for i, row in enumerate(rows) if i not in removal]
            calls.append(("unknown", formal_text([dummy, *remaining], goal)))
    tsv = "".join(f"{answer}\t{formal}\n" for answer, formal in calls)
    subprocess.run([engine], input=tsv, encoding="utf-8", check=True)


def build(out, engine=None):
    out.mkdir(parents=True, exist_ok=True)
    entries = sorted(worlds(), key=lambda row: row[0]["id"])
    if len({p["id"] for p, _, _ in entries}) != len(entries):
        raise ValueError("repeated prompts")
    if engine is not None:
        native_checks(entries, engine)
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "split": "held_diagnostic_only",
        "oracle_sha256": hashlib.sha256(ORACLE.read_bytes()).hexdigest(),
        "worlds": len({k["world_id"] for _, k, _ in entries}),
        "arm_counts": Counter(k["arm"] for _, k, _ in entries),
        "files": {},
    }
    for i, filename in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        plain = "".join(
            json.dumps(r[i], ensure_ascii=False, sort_keys=True) + "\n" for r in entries
        ).encode()
        payload = gzip.compress(plain, mtime=0)
        (out / filename).write_bytes(payload)
        manifest["files"][filename] = {
            "rows": len(entries),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    cli.add_argument("--engine", type=Path)
    args = cli.parse_args()
    build(args.out, args.engine)
