"""Read back the English independently of generation. Run without -O."""
from pathlib import Path
from prepare import build, known, short, novel

if not __debug__:
    raise RuntimeError("enable assertions")
root = Path(__file__).parent
targets = {}
for panel, expected in build():
    rows = (root / (panel+".tsv")).read_text().splitlines()
    assert rows == expected and len(rows) == len(set(rows))
    names = set()
    for j in range(0, len(rows), 2):
        a, b = [r.split("\t") for r in rows[j:j+2]]
        assert a[-1] == b[-1] and a[0] != b[0]
        assert a[1:3] == b[3:5] and b[1:3] == a[3:5]
        tokens = a[-1].split()
        assert len(tokens) <= 21
        mapping = {}
        for sentence in a[-1].split(" .")[:-1]:
            s = [t for t in sentence.split() if t not in ("apparently","still",",")]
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
    assert names == set(short if panel.startswith("new") else novel if panel.startswith("long") else known)
print("Validated", len(targets), "panels including train")
