"""Synthetic attribution, two paired questions per document."""
import random
from pathlib import Path

known = "Alan Beth Cara Dave Erin Fred Glen Hana Inez June Karl Liam Mona Neil Opal Paul".split()
novel = "Alessandra Berenice Christophe Domenica Evangeline Frederick Gabriella Henrietta Isadora Josephine Katarina Leandro Marisol Nathaniel Octavia Penelope".split()
short = "Axel Boyd Cleo Dora Ezra Finn Gary Hope Iris Jack Kyle Lila Milo Nora Orla Pete".split()
traits = "calm kind brave quiet shy proud smart happy sad eager bold tired".split()
sources = "Ada Leo Tom Eve Ivy Max".split()
assert len(set(known + novel + short + sources)) == 54

def make(seed, n, pool, order, gap=False, count=2):
    rng = random.Random(seed)
    for _ in range(n):
        names = rng.sample(pool, count)
        attributes = rng.sample(traits, count)
        speakers = rng.sample(sources, count)
        rev = rng.randrange(2)
        post = rng.randrange(2)
        doc = []
        for i, (name, trait, speaker) in enumerate(zip(names, attributes, speakers)):
            inverse = {"train": rev, "forward": 0, "reverse": 1, "mixed": rev ^ (i % 2), "within": rev ^ (i % 2)}[order]
            tail = post ^ ((i % 2) if order == "mixed" else 0)
            body = [trait, "describes", name] if inverse else [name, "looks", trait]
            if gap:
                body[1:1] = ["apparently", "still"]
            doc += (body + [",", "says", speaker] if tail else [speaker, "says"] + body) + ["."]
        a, b = rng.sample(range(count), 2) if count > 2 else (0, 1)
        for i, other in ((a, b), (b, a)):
            yield "\t".join([speakers[i], str(doc.index(names[i])), str(doc.index(attributes[i])),
                            str(doc.index(names[other])), str(doc.index(attributes[other])), " ".join(doc)])

def build():
    train = list(make(824, 1024, known, "train"))
    yield "train", train
    for label, pool in (("known", known), ("new", short), ("long", novel)):
        for j, order in enumerate(("forward", "reverse", "within", "mixed", "gap", "three")):
            rows = list(make(930+j, 128, pool, order if j < 4 else "mixed", j == 4, 3 if j == 5 else 2))
            assert not ({r.split("\t")[-1] for r in train} & {r.split("\t")[-1] for r in rows})
            yield label + "_" + order, rows

if __name__ == "__main__":
    for name, rows in build():
        assert len(rows) == len(set(rows))
        path = Path(__file__).with_name(name + ".tsv")
        path.write_text("\n".join(rows) + "\n", encoding="utf-8")
