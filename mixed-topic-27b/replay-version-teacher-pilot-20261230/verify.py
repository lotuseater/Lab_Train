"""Verify the published pilot files and control/teacher/held boundaries."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from select_control import normal_prompt, TOPICS

TEACHER = "exact_geometry_version_teacher"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identities(rows):
    return (
        {row["id"] for row in rows},
        {row["group_id"] for row in rows},
        {normal_prompt(row["prompt"]) for row in rows},
    )


def verify(data):
    manifest = json.loads((data / "MANIFEST.json").read_bytes())
    token_audit = (data / "TOKEN-AUDIT.json").read_bytes()
    require(hashlib.sha256(token_audit).hexdigest() == manifest["token_audit_sha256"],
            "digest mismatch: TOKEN-AUDIT.json")

    def read(name):
        content = (data / name).read_bytes()
        require(hashlib.sha256(content).hexdigest() == manifest["files"][name]["sha256"],
                f"digest mismatch: {name}")
        rows = list(map(json.loads, content.splitlines()))
        require(len(rows) == manifest["files"][name]["rows"], f"count mismatch: {name}")
        return rows

    control, mix, held = (read(name) for name in ("control.jsonl", "teacher.jsonl", "held.jsonl"))
    require((len(control), len(mix), len(held)) == (4096, 4096, 720), "wrong pilot size")
    replaced = [i for i, (a, b) in enumerate(zip(control, mix, strict=True)) if a != b]
    require(replaced == manifest["replaced_ordinals"] == list(range(8, 4096, 16)),
            "wrong replacement positions")
    additions = [mix[i] for i in replaced]
    require(all(r["topic"] in TOPICS for r in control), "non-ordinary control topic")
    require(all(control[i]["language"] == "en" for i in replaced), "replaced a non-English row")
    require(all(r["topic"] == TEACHER and r["group_id"].startswith("train-version-")
                for r in additions), "unexpected teacher row")
    require(all(r["topic"] == TEACHER and r["group_id"].startswith("held-version-")
                for r in held), "unexpected held row")
    for train in (control, mix):
        require(Counter(r["language"] for r in train) == {"en": 2048, "uk": 2048},
                "wrong language balance")
        train_ids, _, train_prompts = identities(train)
        require(len(train_ids) == len(train_prompts) == len(train), "duplicate training ID or prompt")
        require(all(not a & b for a, b in zip(identities(train), identities(held), strict=True)),
                "held overlap")
    require(len(identities(control)[1]) == len(control), "reused ordinary group")
    held_ids, held_groups, held_prompts = identities(held)
    require((len(held_ids), len(held_groups), len(held_prompts)) == (720, 48, 720),
            "duplicate or missing held sample")
    require(Counter(Counter(r["group_id"] for r in additions).values()) == {4: 64},
            "wrong dose by teacher world")
    return {"control": len(control), "teacher_mix": len(mix), "replacements": len(additions),
            "held": len(held), "held_worlds": len(held_groups)}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), sort_keys=True))
