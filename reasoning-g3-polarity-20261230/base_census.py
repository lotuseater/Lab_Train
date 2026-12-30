"""Rebuild missing diagnostic slots in exact #397 rows, then run Lab's cue counter."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

PIN = "b81b3009d821f102a33b2e2e836a2564e62f4f90009836c7e22b39c99ffc196b"


def emit(path):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != PIN:
        raise ValueError("wrong G3 refresh train pin")
    for line in gzip.decompress(payload).splitlines():
        row = json.loads(line)
        if row["subject"] != "logic":
            continue
        if "statements" not in row:
            records = re.findall(r"\b(r_\w+)\(([^)]+)\)", row["formal"])
            fields = {"r_fact": ("who", "trait"), "r_not": ("who", "trait"),
                      "r_if": ("trait", "trait2"), "r_ifnot": ("trait", "trait2"),
                      "r_and": ("trait", "trait2", "trait3")}
            row["statements"] = [(slot, dict(zip(fields[slot], args.split(", "), strict=True)))
                                 for slot, args in records]
        assert len(row["statements"]) == len(row["statement_ends"])
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    emit(Path(sys.argv[1]))
