from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, read, panel
from score import paired, score

DATA = HERE / "data"
UK = {
    "known": "відомо",
    "withdrawn": "відкликано",
    "conflict": "суперечність",
    "missing": "немає запису",
    "ambiguity": "неоднозначний псевдонім",
    "no_link": "немає чинного псевдоніма",
    "no_amount": "бракує суми",
}


def oracle(key):
    family = key["source_family"]
    lang = key["language"]
    en = {
        "ambiguity": "ambiguous alias",
        "no_link": "no active alias",
        "no_amount": "missing amount",
    }

    def label(status):
        return en.get(status, status) if lang == "en" else UK[status]

    def value(amount):
        return "-" if amount is None else str(amount)

    if family == "uncertain-shared-cutoff":
        return "/".join(map(str, key["probability"]))
    if family == "scope-reinstatement":
        return "\n".join(
            (
                " ".join(key["included"]) or "-",
                str(key["total"]),
                " ".join(key["support"]),
            )
        )
    if family == "shared-cutoff-gaps":
        return "\n".join(
            (
                " | ".join(label(x) for x in key["states"]),
                " | ".join(value(x) for x in key["amounts"]),
                value(key["total"]),
                " | ".join(x or "-" for x in key["support"]),
            )
        )
    state = key["state"] if family == "asof-ledger-versions" else key["status"]
    return "\n".join(
        (label(state), value(key["amount"]), " ".join(key["support"]) or "-")
    )


class PackTest(unittest.TestCase):
    def test_whole_split_rebuild(self):
        with TemporaryDirectory() as tmp:
            panel(Path(tmp))
            for file in DATA.iterdir():
                self.assertEqual(
                    file.read_bytes(), (Path(tmp) / file.name).read_bytes()
                )

    def test_held_prompts_exclude_keys(self):
        inputs = read(DATA / "held-input.jsonl.gz")
        keys = read(DATA / "held-key.jsonl.gz")
        self.assertEqual([r["id"] for r in inputs], [r["id"] for r in keys])
        self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))

    def test_scoring_uses_all_sources_and_paired_worlds(self):
        keys = read(DATA / "held-key.jsonl.gz")
        synthetic = [{"id": k["id"], "answer": oracle(k)} for k in keys]
        good = score(keys, synthetic)
        self.assertEqual(good["overall"]["complete_rows"], 4416)
        self.assertEqual(good["overall"]["complete_worlds"], 90)
        missing = score(keys, synthetic[1:])
        self.assertEqual(missing["overall"]["missing"], 1)
        self.assertEqual(paired(good, missing)["overall"]["lost"], 1)


if __name__ == "__main__":
    unittest.main()
