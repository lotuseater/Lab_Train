"""Generate a held crossed reading/calculation/writing control for counts."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import random

SMALL = {
    "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),
    "uk": "нуль один два три чотири п'ять шість сім вісім дев'ять десять одинадцять дванадцять тринадцять чотирнадцять п'ятнадцять шістнадцять сімнадцять вісімнадцять дев'ятнадцять".split(),
}
DECADES = {
    "en": "twenty thirty forty fifty sixty seventy eighty ninety".split(),
    "uk": "двадцять тридцять сорок п'ятдесят шістдесят сімдесят вісімдесят дев'яносто".split(),
}
SURFACES = ("digits", "words")
TASKS = ("copy", "compute")
PLACES = {
    "en": ("the craft fair", "the library sale", "the gallery workshop", "the school open day"),
    "uk": ("для ярмарку", "для бібліотечного розпродажу", "для майстерні в галереї", "для шкільного свята"),
}


def words(value, lang):
    if value < 20:
        return SMALL[lang][value]
    tens, units = divmod(value, 10)
    return DECADES[lang][tens - 2] + (("-" if lang == "en" else " ") + SMALL[lang][units] if units else "")


def render(lang, family, task, in_surface, out_surface, result, start, plus, minus):
    quantities = (result,) if task == "copy" else (start, plus, minus)
    numbers = [words(v, lang) if in_surface == "words" else str(v) for v in quantities]
    place = PLACES[lang][family]
    if lang == "en":
        intro = f"This is the label-box record for {place}."
        if task == "copy":
            body = f"Final count in the box: {numbers[0]}."
            question = "What final count does the record give?"
        else:
            body = (f"Opening count in the box: {numbers[0]}. "
                    f"Added to the box: {numbers[1]}. Taken from the box: {numbers[2]}.")
            question = "What is the final count in the box?"
        form = ("Write only the number in Arabic digits." if out_surface == "digits"
                else "Write only the number in English words.")
    else:
        intro = f"Це облік наліпок у коробці {place}."
        if task == "copy":
            body = f"Підсумкова кількість у коробці: {numbers[0]}."
            question = "Яку підсумкову кількість зазначено в записі?"
        else:
            body = (f"Початкова кількість у коробці: {numbers[0]}. "
                    f"Додали в коробку: {numbers[1]}. Забрали з коробки: {numbers[2]}.")
            question = "Яка підсумкова кількість у коробці?"
        form = ("Запишіть лише число арабськими цифрами." if out_surface == "digits"
                else "Запишіть лише число українськими словами.")
    return f"{intro}\n{body}\n{question} {form}"


def worlds():
    for result in range(64):
        for family in range(4):
            rng = random.Random(5802_000 + result * 4 + family)
            # Require nonzero changes, nonnegative intermediate balances, and a
            # distinct initial balance. Most targets are absent from compute inputs.
            candidates = [
                (start, plus, start + plus - result)
                for start in range(max(2, result - 17), min(68, result + 18))
                for plus in range(2, 20)
                if result not in (start, plus, start + plus - result)
                and 2 <= start + plus - result <= 31
            ]
            yield result, family, rng.choice(candidates)


def rows():
    id_rng = random.Random(5802_001)
    world_ids = id_rng.sample(range(1 << 48), 256)
    id_rng.shuffle(world_ids)
    for world_id, (value, family, (start, plus, minus)) in zip(world_ids, worlds(), strict=True):
        # IDs are for transport and must never be included in a model prompt.
        world = f"{world_id:012x}"
        for lang in ("en", "uk"):
            for task in TASKS:
                for source in SURFACES:
                    for output in SURFACES:
                        identity = f"cs-{world}/{lang}/{task}/{source}/{output}"
                        yield (
                            {"id": identity, "prompt": render(lang, family, task, source, output,
                                                              value, start, plus, minus)},
                            {"id": identity, "world": world, "lang": lang, "task": task, "source": source,
                             "output": output, "value": value, "family": family,
                             "answer": str(value) if output == "digits" else words(value, lang)},
                        )


def write_pack(out):
    out.mkdir(parents=True, exist_ok=True)
    inputs, keys = zip(*rows(), strict=True)
    files = {}
    for name, records in (("held-input.jsonl.gz", inputs), ("held-key.jsonl.gz", keys)):
        data = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records)
        stream = io.BytesIO()
        with gzip.GzipFile(fileobj=stream, mode="wb", compresslevel=9, mtime=0) as archive:
            archive.write(data.encode())
        payload = stream.getvalue()
        (out / name).write_bytes(payload)
        files[name] = {"rows": len(records), "sha256": hashlib.sha256(payload).hexdigest()}
    manifest = {"license": "CC0-1.0", "split": "held-only", "worlds": 256,
                "targets": "0–63, four worlds per target, 16 renderings per world",
                "provenance": ["BOARD 11499", "BOARD 11503", "BOARD 11511"], "files": files}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    write_pack(cli.parse_args().out)
