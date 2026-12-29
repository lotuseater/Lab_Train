"""Independently read focal binding labels and check immutable matched quartets."""

from collections import Counter, defaultdict
from pathlib import Path
import json
import os
import re
import tempfile
import unittest

from tokenizers import Tokenizer

from build import ARMS, HERE, PARENT, TOKENIZER_SHA, build, rows, sha

DATA = HERE / "data"
ANCHOR = re.compile(
    r"(?P<person>\w+) goes by (?P<nick>\w+) and is the (?P<shift>early|late)-shift (?P<role>\w+)\."
)
NAME = re.compile(r"\b(?:called|by|as|name) (\w+)\b$")
SHIFT = re.compile(r"\b(early|late)(?:-shift| shift)\b")


def bindings(prompt, mention, entities):
    anchors = [ANCHOR.fullmatch(line) for line in prompt.splitlines()[:2]]
    inverse = {person: key for key, person in entities.items()}
    if {m["person"] for m in anchors} != set(inverse):
        raise ValueError("roster names fail to identify the two canonical entities")
    if mention.startswith("One"):
        witnesses = [a for a in anchors if a["role"] in mention]
    elif shift := SHIFT.search(mention):
        witnesses = [
            a for a in anchors if a["shift"] == shift[1] and a["role"] in mention
        ]
    else:
        nickname = NAME.search(mention)[1] if NAME.search(mention) else mention
        witnesses = [a for a in anchors if a["nick"] == nickname]
    return sorted(inverse[a["person"]] for a in witnesses)


class IdentityTwinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = list(rows(DATA / "held-key.jsonl.gz"))
        cls.inputs = {r["id"]: r["prompt"] for r in rows(DATA / "held-input.jsonl.gz")}

    def test_matched_control_and_different_bindings(self):
        quartets = defaultdict(dict)
        original = {
            (r["wording"]["from_split"], r["seed"], r["index"]): r for r in rows(PARENT)
        }
        self.assertEqual(len(original), 513)
        self.assertEqual(len(self.inputs), 2052)
        for k in self.keys:
            prompt = self.inputs[k["id"]]
            (gold,) = k["mention_entity"]
            text = prompt.encode()[gold["start_byte"] : gold["end_byte"]].decode()
            self.assertEqual(text, gold["text"])
            candidates = bindings(prompt, text, k["entities"])
            self.assertEqual(candidates, sorted(gold["candidate_ids"]))
            self.assertEqual(
                gold["entity_id"], candidates[0] if len(candidates) == 1 else None
            )
            self.assertEqual(
                candidates, sorted(r["entity_id"] for r in k["possible_records"])
            )
            answers = {o["answer"] for o in k["possible_records"]}
            if len(candidates) > 1:
                self.assertEqual(len(answers), 2)
                self.assertEqual(k["answer"], "unknown")
            else:
                self.assertEqual(answers, {k["answer"]})
            source = original[k["source_split"], k["source_seed"], k["source_index"]]
            body = source["prompt"].encode()[: source["statement_ends"][-1]].decode()
            self.assertEqual(prompt.splitlines()[2], body)
            quartets[k["world_id"]][k["arm"]] = k
        self.assertEqual(len(quartets), 513)
        sign = Counter(
            k["answer"]
            for k in self.keys
            if k["subject"] == "logic" and k["arm"] == ARMS[0]
        )
        self.assertEqual(sign, {"true": 129, "false": 129})
        for k in quartets.values():
            self.assertEqual(set(k), set(ARMS))
            a, b, c, d = (k[n] for n in ARMS)
            self.assertNotEqual(a["answer"], b["answer"])
            self.assertEqual(
                a["mention_entity"][0]["text"], b["mention_entity"][0]["text"]
            )
            self.assertIn(c["answer"], (a["answer"], b["answer"]))
            self.assertEqual(len({row["prompt_tokens"] for row in (a, b, c, d)}), 1)
            self.assertEqual(
                Counter(re.findall(r"\w+|[^\w\s]", self.inputs[a["id"]])),
                Counter(re.findall(r"\w+|[^\w\s]", self.inputs[b["id"]])),
            )

    def test_tokenizer_and_frozen_bytes(self):
        path = os.environ.get("W72_IDENTITY_TOKENIZER")
        if path is None:
            self.skipTest("set W72_IDENTITY_TOKENIZER to the pinned JSON file")
        path = Path(path)
        self.assertEqual(sha(path), TOKENIZER_SHA)
        tok = Tokenizer.from_file(str(path))
        for start in range(0, len(self.keys), 128):
            batch = self.keys[start : start + 128]
            tokens = tok.encode_batch(
                [self.inputs[k["id"]] for k in batch], add_special_tokens=False
            )
            self.assertEqual(
                [len(x.ids) for x in tokens], [k["prompt_tokens"] for k in batch]
            )
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(path, out)
            manifest = json.loads((DATA / "MANIFEST.json").read_text())
            self.assertEqual(manifest["equal_token_length_quartets"], 513)
            for p in DATA.iterdir():
                self.assertEqual(p.read_bytes(), (out / p.name).read_bytes())


if __name__ == "__main__":
    unittest.main()
