"""Render independent bilingual version-date evaluation worlds."""
import argparse
from dataclasses import dataclass
import gzip
import hashlib
import io
import json
from pathlib import Path
import random

LANGUAGES = ("en", "uk")
CUTS = ("none", "boundary", "between", "latest")
ORDERS = ("shuffled", "reversed")
OFFSETS = (0, 100)


@dataclass(frozen=True)
class Record:
    site: str
    field: int
    year: int
    value: int


def worlds():
    for index in range(64):
        rng = random.Random(5780_000 + index)
        sites = tuple(f"{name}-{index + 101}" for name in ("Aster", "Astra"))
        site, foil = sites if index % 2 == 0 else sites[::-1]
        field = (index // 2) % 2
        count = 3 if index < 32 else 7
        first = rng.randint(1950, 1974)
        offsets = sorted(rng.sample(range(8, 42, 2), count - 1))
        dates = [first, *(first + x for x in offsets)]
        values = iter(rng.sample(range(12, 100), 3 * count + 1))
        records = [Record(site, field, year, next(values)) for year in dates]
        cuts = dict(zip(CUTS, (first - 1, first, dates[-2] + 1,
                               dates[-1]), strict=True))
        # Both look-alike key classes include an eligible record at every query.
        # At later cutoffs some tie the correct year and some are more recent.
        for year in dates:
            records.extend((Record(site, 1 - field, year - 1, next(values)),
                            Record(foil, field, year, next(values))))
        records.append(Record(foil, field, first - 1, next(values)))
        rng.shuffle(records)
        expected = dict(zip(CUTS, (None, records_at(dates[0], records, site, field),
                                   records_at(dates[-2], records, site, field),
                                   records_at(dates[-1], records, site, field)), strict=True))
        yield index, site, field, cuts, records, expected


def records_at(year, records, site, field):
    return next(row for row in records if (row.year, row.site, row.field) == (year, site, field))


def render(lang, records, site, field, cutoff, offset, style):
    en_fields = ("reading-room seats", "event slots")
    uk_fields = ("місця в читальній залі", "місця для подій")
    if lang == "en":
        intro = ("These library figures take effect from the year shown.",
                 "The catalogue lists the year each library figure first applied.")[style]
        lines = [f"{r.year + offset}: branch {r.site} recorded {r.value} {en_fields[r.field]}."
                 for r in records]
        query = f"At the end of {cutoff + offset}, how many {en_fields[field]} applied at branch {site}?"
        instruction = "Use the latest applicable figure. Answer as VALUE YEAR, or NONE."
    else:
        intro = ("Ці показники бібліотеки діють із зазначеного року.",
                 "У каталозі зазначено рік, з якого діє кожен показник бібліотеки.")[style]
        lines = [f"{r.year + offset}: філія {r.site}, {uk_fields[r.field]} — {r.value}."
                 for r in records]
        query = f"Філія {site}: скільки було на кінець {cutoff + offset} року? Показник — {uk_fields[field]}."
        instruction = "Візьміть останній чинний показник. Формат відповіді — ЧИСЛО РІК або NONE."
    return "\n".join((intro, *lines)), f"{query}\n{instruction}"


def items():
    for index, site, field, cuts, records, expected in worlds():
        world = f"version-date-held-{index:03}"
        for lang in LANGUAGES:
            for order in ORDERS:
                ordered = records if order == "shuffled" else records[::-1]
                for offset in OFFSETS:
                    for cut in CUTS:
                        context, question = render(lang, ordered, site, field, cuts[cut], offset, index % 2)
                        identity = f"{world}/{lang}/{order}/{offset}/{cut}"
                        yield ({"id": identity, "context": context, "question": question},
                               {"id": identity, "world": world, "lang": lang, "order": order,
                                "offset": offset, "cut": cut, "versions": (len(records) - 1) // 3,
                                "value": expected[cut].value if expected[cut] else None,
                                "year": expected[cut].year + offset if expected[cut] else None})


def write_pack(out):
    out.mkdir(parents=True, exist_ok=True)
    prompts, keys = zip(*items(), strict=True)
    files = {}
    for name, rows in (("held-input.jsonl.gz", prompts), ("held-key.jsonl.gz", keys)):
        payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
        stream = io.BytesIO()
        with gzip.GzipFile(fileobj=stream, mode="wb", compresslevel=9, mtime=0) as archive:
            archive.write(payload.encode())
        compressed = stream.getvalue()
        (out / name).write_bytes(compressed)
        files[name] = {"rows": len(rows), "sha256": hashlib.sha256(compressed).hexdigest()}
    manifest = {"license": "CC0-1.0", "worlds": 64, "split": "held-only",
                "purpose": "Versioned library figures, bilingual date and key counterfactuals",
                "provenance": ["BOARD 11451", "BOARD 11454", "BOARD 11464"],
                "files": files}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    write_pack(cli.parse_args().out)
