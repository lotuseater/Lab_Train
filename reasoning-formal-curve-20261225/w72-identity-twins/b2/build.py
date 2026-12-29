"""Adapt all four frozen #315 arms to the Stage B2 statement layout."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
TWINS = HERE.parent / "data"
SOURCE = HERE.parent.parent / "w72-alias" / "alias-held-control.jsonl.gz"
PINS = {
    SOURCE: "27b3fa7c7bf1c6fc91f8dcc89694c5dcf17b604b70e30b8452a3797563a46c20",
    TWINS / "held-input.jsonl.gz": "78690c0ebe7e9edf99c46c6b779094d7597cacfa76d2144d7de2dabf213419e9",
    TWINS / "held-key.jsonl.gz": "ea548aed2655a7e2dd7af9d24e782012eb41cbf187cbd90629c751c9f4bdaed8",
}
ROSTER = re.compile(r"(\w+) goes by (\w+) and is the (early|late)-shift (\w+)\.")
WORD = re.compile(r"\b[A-Za-z]+\b")


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def source_key(row):
    return row["index"], row["seed"], row["wording"]["from_split"], row["subject"]


def twin_key(row):
    return row["source_index"], row["source_seed"], row["source_split"], row["subject"]


def adapt(source, old, key):
    raw = old["prompt"].encode()
    first, second, _ = raw.split(b"\n", 2)
    roster = {}
    for line in (first, second):
        name, nick, shift, role = ROSTER.fullmatch(line.decode()).groups()
        roster[name] = (nick, shift, role)
    if set(roster) != set(key["entities"].values()):
        raise ValueError("roster mismatch")

    mention = key["mention_entity"][0]
    start = mention["start_byte"]
    end = mention["end_byte"]
    tail = raw[end:].decode()
    suffix, question, answer_cue = tail.split("\n")
    original_body = source["prompt"].encode()
    if (
        raw[start:end].decode() != mention["text"] or answer_cue != "Answer:"
        or raw[len(first) + len(second) + 2:start - 1] != original_body[:source["statement_ends"][-1]]
    ):
        raise ValueError(f"frozen prompt alignment: {old['id']}")

    remaining = dict(roster)
    statements = []
    previous = 0
    for stop in source["statement_ends"]:
        sentence = original_body[previous:stop].decode()
        previous = stop

        def introduce(match):
            person = match[0]
            if person not in remaining:
                return person
            nick, shift, role = remaining.pop(person)
            return f"{person} (called {nick}, the {shift}-shift {role})"

        statements.append(WORD.sub(introduce, sentence))
    if remaining:
        raise ValueError("roster subject absent from background")

    arm = key["arm"]
    surface = mention["text"]
    completions = key["possible_records"]
    projection = "resolved"
    aliases = []
    formal = completions[0]["formal"]
    if arm == "qualified_role":
        person = key["entities"][mention["entity_id"]]
        shift = roster[person][1]
        # Native B2 uses the last word as the candidate. The qualifier
        # must distinguish early and late even when both have the same role.
        surface = f"The {roster[person][2]} whose shift is {shift}"
        aliases.append([surface, len(statements), person])
    elif arm == "same_name_alias":
        aliases.append([surface, len(statements), key["entities"][mention["entity_id"]]])
    elif arm in {"distinct_person", "unresolved_role"}:
        # No alias supervision in these arms. Preserve a visible subject
        # for B2 layout, and retain canonical completions in the held key.
        projection = "distinct_surface" if arm == "distinct_person" else "unresolved_surface"
        atom = WORD.findall(surface)[-1]
        if atom.casefold() in {name.casefold() for name in roster}:
            raise ValueError("surface projection collides with a roster person")
        base, probe, query = formal.rsplit("; ", 2)
        probe = re.sub(r"(?<=\()[A-Za-z]+(?=,)", atom, probe, count=1)
        formal = f"{base}; {probe}; {query.split(' => ')[0]} => {key['answer']}"
    else:
        raise ValueError(f"unknown arm {arm}")

    prefix = "".join(statements) + "\n"
    rendered = prefix + surface + suffix + "\n" + question
    cursor = 0
    ends = []
    for sentence in (*statements, "\n" + surface + suffix):
        cursor += len(sentence.encode())
        ends.append(cursor)
    prompt = rendered + "\nAnswer:"
    ident = hashlib.sha256(("b2-identity-twins/" + old["id"] + "/" + prompt).encode()).hexdigest()
    row = dict(id=ident, prompt=prompt, statement_ends=ends, question_end=len(rendered.encode()),
               formal=formal, answer=key["answer"], subject=key["subject"], alias=aliases,
               arm=arm, world_id=key["world_id"], projection=projection)
    offset = len(prefix.encode())
    transformed_mention = dict(mention, text=surface, start_byte=offset, end_byte=offset + len(surface.encode()))
    updated_key = {k: v for k, v in key.items() if k != "prompt_tokens"}
    return row, dict(updated_key, id=ident, source_id=old["id"], mention_entity=[transformed_mention])


def build(out):
    for path, pin in PINS.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError(f"unexpected source checksum: {path}")
    source = {source_key(r): r for r in read(SOURCE)}
    frozen_inputs = {r["id"]: r for r in read(TWINS / "held-input.jsonl.gz")}
    frozen_keys = read(TWINS / "held-key.jsonl.gz")
    if len(source) != 513 or len(frozen_inputs) != len(frozen_keys) or len(frozen_keys) != 2052:
        raise ValueError("incomplete frozen corpus")
    rows, keys = zip(*(adapt(source[twin_key(row)], frozen_inputs[row["id"]], row) for row in frozen_keys), strict=True)
    if len({row["id"] for row in rows}) != 2052:
        raise ValueError("duplicate B2 rows")
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, data in (
        ("held-input.jsonl.gz", (dict(id=r["id"], prompt=r["prompt"]) for r in rows)),
        ("b2-held-resolved.jsonl.gz", (r for r in rows if r["arm"] != "unresolved_role")),
        ("b2-held-unresolved.jsonl.gz", (r for r in rows if r["arm"] == "unresolved_role")),
        ("held-key.jsonl.gz", keys),
    ):
        lines = [json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in data]
        blob = gzip.compress("".join(lines).encode(), mtime=0)
        (out / name).write_bytes(blob)
        files[name] = dict(rows=len(lines), sha256=hashlib.sha256(blob).hexdigest())
    manifest = dict(
        license="CC0-1.0", language="en", split="held_only", worlds=513, files=files,
        provenance={path.name: sha for path, sha in PINS.items()},
        arms=Counter(row["arm"] for row in rows),
    )
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
