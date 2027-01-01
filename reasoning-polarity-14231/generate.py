"""Training-only crossed Ukrainian clause fragments. No evaluation input."""

import gzip
import json
from collections import Counter
from pathlib import Path

names = ["Mila", "Vito", "Dena", "Simo", "Kora", "Beni", "Olya", "Ivar"]
keys = ["sable", "lilac", "stone", "pearl", "dune", "maple", "aqua", "ivory"]
frames = [
    ("Кожен зі значком ", " одержує значок ", " не одержує значка "),
    ("Людина зі значком ", " має значок ", " не має значка "),
]
rows = []
for i, (head, pos, neg) in enumerate(frames):
    for j, name in enumerate(names):
        for h in range(1, 5):
            a, b = keys[j], keys[(j + h) % 8]
            for sign, mid in enumerate((pos, neg)):
                rule = head + a + mid + b + "."
                fact = f"{name} має значок {a}."
                q = f"Чи має {name} значок {b}?"
                op = "r_ifnot" if sign else "r_if"
                answer = "false" if sign else "true"
                clauses = [
                    (
                        fact,
                        ["r_fact", {"who": name, "trait": a}],
                        f"r_fact({name}, {a})",
                    ),
                    (rule, [op, {"trait": a, "trait2": b}], f"{op}({a}, {b})"),
                ]
                if (j + h) % 2:
                    clauses.reverse()
                text = " ".join(x[0] for x in clauses)
                question = text + "\n" + q
                group = f"pol14231-{j}-{h}"
                rows.append(
                    {
                        "id": f"{group}/{i}/{sign}",
                        "world_id": group,
                        "group_id": group,
                        "split": "train",
                        "licence": "CC0-1.0",
                        "subject": "logic",
                        "language": "uk",
                        "wording": {"language": "uk", "writer": "program:pol14231"},
                        "prompt": question + "\nВідповідь:",
                        "statement_ends": [
                            len(clauses[0][0].encode()),
                            len(text.encode()),
                        ],
                        "question_end": len(question.encode()),
                        "statements": [c[1] for c in clauses],
                        "question": ["q_logic", {"who": name, "trait": b}],
                        "formal": "; ".join(c[2] for c in clauses)
                        + f"; q_logic({name}, {b}) => {answer}.",
                        "answer": answer,
                    }
                )
assert len({r["prompt"] for r in rows}) == 128
assert Counter(r["answer"] for r in rows) == Counter(true=64, false=64)
Path("train.jsonl.gz").write_bytes(
    gzip.compress(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode(), mtime=0
    )
)
