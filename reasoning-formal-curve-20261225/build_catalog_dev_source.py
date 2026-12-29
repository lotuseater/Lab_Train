"""Draw new formal source worlds for the tollens and evidence catalog dev splits."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys

PINS = {
    "formal.py": "4eb14ea5ea40e47d70c6a166218eb4fe80610790400bbd617e16877458ee1f05",
    "lessons.py": "7e4e246f5dd97fadd993732ab522047507a5c879862d9eb84f9f6f610df58a8a",
    "wordings.json": "36c2894a1be08578cb4b40ec6fb2ecbe2a6d0bfdb77d21eac3ee1e4601387f59",
}
SEED = 1012310124


def build(code, out):
    for name, pin in PINS.items():
        if hashlib.sha256((code / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"unexpected source: {name}")
    sys.path.insert(0, str(code))
    import formal
    import lessons

    wordings = lessons.Wordings(code / "wordings.json")
    with out.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as file:
        for subject in ("logic", "ahead"):
            for i in range(768):
                rec = formal._Recording(wordings)
                rng = random.Random(f"catalog dev {SEED} {subject} {i}")
                for _ in range(1000):
                    kind, prompt, _, answer, _ = lessons.question(
                        formal.LESSON[subject], rng, i, 1, 5 if subject == "logic" else 3, False, rec)
                    if kind == subject:
                        break
                else:
                    raise ValueError(f"unavailable draw: {subject}/{i}")
                body, ask, _ = prompt.split("\n")
                texts = formal._sentences(body, rec.said)
                statements = [rec.said[text] for text in texts]
                question = rec.said[ask]
                if reason := formal.check(statements, question) or formal.grounded(statements, question, prompt):
                    raise ValueError(reason)
                ends, end = [], 0
                for text in texts:
                    end += len(text.encode())
                    ends.append(end)
                    end += 1
                templates = []
                for text, (slot, attrs) in zip((*texts, ask), (*statements, question), strict=True):
                    rendered = [s.format(**attrs) for s in wordings.taught[slot]]
                    index = next(j for j, s in enumerate(rendered) if s[:1].upper() + s[1:] == text)
                    templates.append([slot, 2200 + index, "catalog-dev-base"])
                row = dict(subject=subject, split="catalog-dev", seed=SEED,
                           index=i + (768 if subject == "ahead" else 0),
                           prompt=prompt, answer=answer, statements=statements, question=question,
                           statement_ends=ends, question_end=len(f"{body}\n{ask}".encode()),
                           wording=dict(language="en", writer=wordings.writer, templates=templates))
                file.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("catalog-dev-source.jsonl.gz"))
    args = parser.parse_args()
    build(args.code, args.out)
