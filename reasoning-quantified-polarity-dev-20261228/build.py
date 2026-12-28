"""Build matched quantified polarity development worlds from finite registries."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
LANGS = ("en", "uk")
STATES = ((1,1,1),(-1,-1,-1),(1,-1,0),(1,0,0),(-1,0,0),(0,0,0))
PARTNER = (1,0,5,4,3,2)
NAMES = ("Ceramic sample register", "Fabric swatch register", "Poster proof register")
UK_NAMES = ("Реєстр зразків кераміки", "Реєстр зразків тканини", "Реєстр пробних плакатів")
STATUS = {"en": {-1:"failed",0:"unrecorded",1:"passed"},
          "uk": {-1:"не пройшов",0:"немає запису",1:"пройшов"}}
LABEL = {"en": {"true":"true","false":"false","unknown":"unknown"},
         "uk": {"true":"істина","false":"хиба","unknown":"невідомо"}}
CODE = r"[A-Z]{2}[2-9]"


def direct(values, mode):
    sought = 1 if mode == "all" else -1
    if -sought in values:
        return "false"
    return "true" if all(v == sought for v in values) else "unknown"


def worlds_oracle(values, mode):
    completions = product(*((0,1) if v == 0 else (int(v == 1),) for v in values))
    valid = {all(bool(v) == (mode == "all") for v in row) for row in completions}
    return "unknown" if len(valid) == 2 else "true" if True in valid else "false"


def render(lang, family, groups, state, order, mode):
    en = lang == "en"
    a, b = groups
    adjective = NAMES[family] if en else UK_NAMES[family]
    memberships = [
        f"Series A: {' '.join(a)}." if en else f"Серія A: {' '.join(a)}.",
        f"Series B: {' '.join(b)}." if en else f"Серія B: {' '.join(b)}.",
    ]
    facts = [f"{code} = {STATUS[lang][state[code]]}." for code in order]
    explanation = ("These are the only members of each series. Unrecorded means the result could be pass or fail."
                   if en else "Це всі зразки кожної серії. Якщо запису немає, зразок міг пройти або не пройти перевірку.")
    ask = ("All samples in series A passed. Is this statement true, false or unknown?"
           if mode == "all" else "No samples in series A passed. Is this statement true, false or unknown?") if en else (
           "Усі зразки серії A пройшли перевірку. Це істина, хиба чи невідомо?" if mode == "all" else
           "Жоден зразок серії A не пройшов перевірку. Це істина, хиба чи невідомо?")
    return "\n".join((adjective, explanation, *memberships, *facts, ask))


def parse(prompt, lang):
    _, _, a, b, *rows, question = prompt.splitlines()
    groups = tuple(tuple(re.findall(CODE,r)) for r in (a,b))
    if len(set(x for g in groups for x in g)) != 6 or any(len(g)!=3 for g in groups):
        raise ValueError("series membership")
    lookup = {written: value for value,written in STATUS[lang].items()}
    observed = {}
    for row in rows:
        item, mark = re.fullmatch(rf"({CODE}) = (.+)\.", row).groups()
        if item in observed:
            raise ValueError("duplicated record")
        observed[item] = lookup[mark]
    if set(observed) != set(groups[0]+groups[1]):
        raise ValueError("record coverage")
    prefix = "All " if lang=="en" else "Усі "
    return tuple(observed[i] for i in groups[0]), "all" if question.startswith(prefix) else "none"


def build(out):
    rng = random.Random(747616)
    codes = [p+n for p in "BA BC BD BE BF BG BH BJ BK BL BM BN DA DC DD DE DF DG DH DJ DK DL DM DN".split()
             for n in "23456789"]
    inputs, keys = [], []
    pairs, cue = defaultdict(dict), defaultdict(Counter)
    for w in range(72):
        sample = rng.sample(codes,6)
        groups = sample[:3], sample[3:]
        order = rng.sample(sample,6)
        perm = [rng.sample(range(3), 3) for _ in (0,1)]
        for condition, mode, arm, lang in product(range(6), ("all","none"), (0,1), LANGS):
            source = (STATES[condition],STATES[PARTNER[condition]])
            known = {item:source[g ^ arm][perm[g][i]] for g in (0,1) for i,item in enumerate(groups[g])}
            text = render(lang,w%3,groups,known,order,mode)
            visible, parsed_mode = parse(text,lang)
            gold = direct(visible,mode)
            if parsed_mode != mode or worlds_oracle(visible,mode) != gold:
                raise ValueError("oracle disagreement")
            world = f"quant-polarity-dev-{w:03d}"
            identifier = f"{world}-{condition}-{mode}-{arm}-{lang}"
            key = {"id":identifier,"world":world,"language":lang,"condition":condition,
                   "mode":mode,"arm":arm,"verdict":gold,"label":LABEL[lang][gold]}
            inputs.append({"id":identifier,"prompt":text})
            keys.append(key)
            pairs[world,condition,mode,lang][arm] = (
                gold,Counter(re.findall(r"\w+|[^\w\s]",text)))
            cue[world,mode,lang][gold] += 1
    if any(a[0]==b[0] or a[1]!=b[1] for a,b in (v.values() for v in pairs.values())):
        raise ValueError("record swap failed to isolate binding")
    out.mkdir(parents=True,exist_ok=True)
    files = {}
    for name, rows in (("dev-input",inputs),("dev-key",keys)):
        path = out/f"{name}.jsonl.gz"
        raw = "".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows)
        path.write_bytes(gzip.compress(raw.encode(),mtime=0))
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"id":"quantified-polarity-dev-20261228","license":"CC0-1.0","split":"development-only",
                "seed":747616,"files":files,"rows":len(inputs),"worlds":72,"swap_pairs":len(pairs),
                "question_mode_ceiling":sum(max(d.values()) for d in cue.values()),
                "labels":Counter(r["verdict"] for r in keys)}
    (out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=HERE/"data")
    build(p.parse_args().out)
