"""Matched count replay for the tens-role hypothesis in BOARD 11561."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import random

STREAMS = {"train-control": 120, "train-role": 140, "held-two-digit": 40,
           "held-three-digit-control": 120, "held-three-digit-role": 140}


def render(lang, held, opening, add, remove):
    if lang == "en":
        if held:
            return (f"The puzzle room counted {opening} counters at opening. Staff took out {remove}, "
                    f"then put in {add}. How many counters are there now? Answer with digits only.")
        return (f"A community hall opened with {opening} tokens in a box. Volunteers added {add} "
                f"tokens and then removed {remove}. How many remain? Answer with digits only.")
    if held:
        return (f"На початку дня в кімнаті головоломок було {opening} фішок. Спочатку забрали {remove}, "
                f"потім додали {add}. Скільки фішок тепер? Дайте відповідь лише цифрами.")
    return (f"На початку дня в коробці громадського центру було {opening} жетонів. Волонтери додали "
            f"{add} жетонів, а потім забрали {remove}. Скільки залишилося? Дайте відповідь лише цифрами.")


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, start in STREAMS.items():
        held = name.startswith("held")
        rows = []
        for slot in range(20):
            rng = random.Random(11561_000 + slot)
            # Disjoint change pairs for train and held; the corresponding arms
            # use the same changes and differ only by the opening count.
            changes = rng.sample([(a, b) for a in range(4, 16) for b in range(4, 16) if a != b], 12)
            for variant, (add, remove) in enumerate(changes[8:] if held else changes[:8]):
                value = start + slot
                opening = value - add + remove
                group = f'place-{"held" if held else "train"}-{slot:02}-{variant}'
                for lang in ("en", "uk"):
                    row = {"id": f"{group}/{lang}", "group_id": group, "language": lang,
                           "topic": "count-tens-role", "prompt": render(lang, held, opening, add, remove),
                           "response": str(value)}
                    rows.append(row)
        path = out / f"{name}.jsonl"
        payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
        path.write_bytes(payload)
        files[path.name] = {"sha256": hashlib.sha256(payload).hexdigest(), "rows": len(rows),
                            "worlds": len(rows) // 2}
    manifest = {"license": "CC0-1.0", "task": "tens role transfer to held 40–59", "files": files}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    build(cli.parse_args().out)
