"""Matched English and Ukrainian evaluation only, using four question headers."""

import gzip
import json
from collections import Counter
from pathlib import Path

people = ["Nira", "Leto", "Tavi", "Sela", "Remi", "Pavo"]
traits = ["opal", "zinc", "moss", "jade", "flax", "ruby"]
headers = {
    "plain": "",
    "marks": "[--- --- --- ---] ",
    "repeat": "[Vex Vex Vex Vex] ",
    "four": "[Vex Lom Zup Kiv] ",
}
assert len({len(v) for v in headers.values() if v}) == 1
rows = []
for w, who in enumerate(people):
    other = people[(w + 1) % 6]
    a, b, c, q, d = (traits[(w + j) % 6] for j in range(5))
    for lang in ("en", "uk"):
        for condition, header in headers.items():
            for k, trait in enumerate((a, b, c)):
                label = ("true", "false", "unknown")[k]
                clauses = [
                    ("r_fact", {"who": who, "trait": trait}),
                    ("r_if", {"trait": a, "trait2": q}),
                    ("r_ifnot", {"trait": b, "trait2": q}),
                    ("r_fact", {"who": other, "trait": d}),
                ]
                clauses = clauses[w % 4 :] + clauses[: w % 4]
                text = ""
                ends = []
                for op, fields in clauses:
                    x = fields["trait"]
                    if op == "r_fact":
                        n = fields["who"]
                        line = (
                            f"{n} has the {x} badge."
                            if lang == "en"
                            else f"{n} має значок {x}."
                        )
                    else:
                        no = op == "r_ifnot"
                        line = (
                            f"Anyone with the {x} badge {'does not have' if no else 'has'} the {q} badge."
                            if lang == "en"
                            else f"Кожен зі значком {x} {'не має значка' if no else 'має значок'} {q}."
                        )
                    text += (" " if text else "") + line
                    ends.append(len(text.encode()))
                text += (
                    "\n"
                    + header
                    + (
                        f"Does {who} have the {q} badge?"
                        if lang == "en"
                        else f"Чи має {who} значок {q}?"
                    )
                )
                question = ("q_logic", {"who": who, "trait": q})
                formal = (
                    "; ".join(
                        f"{op}({', '.join(fields.values())})"
                        for op, fields in clauses + [question]
                    )
                    + f" => {label}."
                )
                pos = {
                    v["trait2"]
                    for op, v in clauses
                    if op == "r_if" and v["trait"] == trait
                }
                neg = {
                    v["trait2"]
                    for op, v in clauses
                    if op == "r_ifnot" and v["trait"] == trait
                }
                assert (
                    not pos & neg
                    and ("true" if q in pos else "false" if q in neg else "unknown")
                    == label
                )
                group = f"matched14199-{w}"
                rows.append(
                    {
                        "id": f"{group}/{lang}/{condition}/{(k + w) % 3}",
                        "group_id": group,
                        "world_id": group,
                        "subject": "logic",
                        "split": "dev",
                        "language": lang,
                        "header": condition,
                        "wording": {"language": lang, "writer": "program:matched14199"},
                        "prompt": text
                        + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                        "question_end": len(text.encode()),
                        "statement_ends": ends,
                        "statements": clauses,
                        "question": question,
                        "answer": label,
                        "formal": formal,
                        "licence": "CC0-1.0",
                    }
                )
assert len({r["prompt"] for r in rows}) == len({r["id"] for r in rows}) == 144
assert set(Counter(r["formal"] for r in rows).values()) == {8}
Path("dev.jsonl.gz").write_bytes(
    gzip.compress(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode(), mtime=0
    )
)
