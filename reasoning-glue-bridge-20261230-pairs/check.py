"""Read back the English independently of generation. Run without -O."""
from pathlib import Path
from collision import stress
from variation import panels
from prepare import build, known, short, novel

if not __debug__:
    raise RuntimeError("enable assertions")
root = Path(__file__).parent
targets = {}
docs = {}
for panel, expected in [*build(), *panels(), *stress()]:
    rows = (root / (panel+".tsv")).read_text().splitlines()
    assert rows == expected and len(rows) == len(set(rows))
    docs[panel] = {r.split("\t")[-1] for r in rows}
    names = set()
    for j in range(0, len(rows), 2):
        a, b = [r.split("\t") for r in rows[j:j+2]]
        assert a[-1] == b[-1] and a[0] != b[0]
        if panel.startswith(("plain_", "fresh_", "repeat_")):
            for r in (a,b):
                assert r[-1].split().count(r[0]) == (2 if panel.startswith("repeat_") else 1)
        assert a[1:3] == b[3:5] and b[1:3] == a[3:5]
        tokens = a[-1].split()
        assert len(tokens) <= 21
        mapping = {}
        for sentence in a[-1].split(" .")[:-1]:
            s = [t for t in sentence.split() if t not in ("apparently","still",",","sometimes","often","very","also")]
            pos = s.index("says")
            speaker = s[pos-1] if pos == 1 else s[-1]
            first, verb, last = s[2:] if pos == 1 else s[:3]
            assert verb in ("looks","describes")
            assert speaker not in mapping
            name, trait = (first,last) if verb == "looks" else (last,first)
            mapping[speaker] = (name,trait)
            names.add(name)
        for x in (a,b):
            assert (tokens[int(x[1])],tokens[int(x[2])]) == mapping[x[0]]
    targets[panel] = names
    assert names == set(short if panel.startswith(("plain_", "fresh_", "repeat_")) or panel.removeprefix("confirm_").startswith("new") else novel if panel.removeprefix("confirm_").startswith("long") else known)
training = docs["train"] | docs["varied"]
screen = set().union(*(v for k,v in docs.items() if not k.startswith("confirm_") and k not in ("train","varied")))
confirm = set().union(*(v for k,v in docs.items() if k.startswith("confirm_")))
assert not training & (screen | confirm) and not screen & confirm
print("Validated", len(targets), "panels including train")
