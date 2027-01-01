"""Generate, pin and independently verify the 256-world prose training member."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import re
import subprocess

HERE = Path(__file__).resolve().parent
PIN_531 = "27b03a53e75540d78e8250c4bbca4f30836d0741"
PIN_527 = "d9a2dc25cdd09eb2291e513411cdd4830f7fc76e"
PATH_531 = "reasoning-reader-prose-13902"
PATH_527 = "reasoning-reader-refresh-13875"
BASE_HASH = "43a890e9e1fcb90f09435af14ab3995f6e8609f7b39a100487899dc8557d6986"
ROLES = {
    "r_fact": ("who", "trait"), "r_not": ("who", "trait"),
    "r_if": ("trait", "trait2"), "r_ifnot": ("trait", "trait2"),
    "r_and": ("trait", "trait2", "trait3"), "q_logic": ("who", "trait"),
}
LABELS = """
Acorn Agate Aster Birch Bramble Bronze Buckthorn Caldera Camellia Cedar Chalk Cherry Chestnut Citrine
Clover Cobalt Coral Cypress Dahlia Dandelion Elm Ember Feldspar Fennel Fig Flint Foxglove Frost Garnet
Granite Hawthorn Hazel Heather Hemlock Holly Indigo Iris Ivory Jasper Juniper Larch Laurel Lilac Linden
Lotus Magnolia Maple Marigold Mint Mistral Moonstone Moss Myrtle Nettle Nutmeg Ochre Olive Onyx Opal
Orchid Osprey Parchment Pebble Peridot Pigeon Pine Plume Poplar Poppy Quartz Quince Raven Reed Resin
Rose Rowan Saffron Sage Schist Sienna Silver Slate Sorrel Sparrow Spruce Starling Sumac Sunstone
Tamarind Tansy Tern Thyme Topaz Umber Verbena Violet Walnut Willow Yarrow Yew Zephyr Zircon
""".split()
STEMS = """Adril Amrel Armel Belin Boral Camen Caril Darel Derin Efren Elvar Esten Faren Fenil Galen Garel
Hadel Halin Ilven Ivar Jarel Jorin Karel Kelan Larin Lenor Marel Mavin Nelar Norin Ordel Orin Parel
Perin Ravel Relan Saril Soren Taril Tavin Uldel Uren Varen Velin Warel Wenar Yadel Yorin Zarel Zorin""".split()
TAILS = "adon ethel irel oris amir enal iana onel".split()
STYLE = {
    "en": {
        "r_if": [
            "The presence of {a} is sufficient to enter {b} on the same record.",
            "In the next column, write {b} for every entry that already shows {a}.",
            "Any record carrying {a} also belongs in the group called {b}.",
            "The ordinary rule sends {a} records to {b} when the list is updated.",
            "When the clerk encounters {a}, the clerk assigns {b} to that entry.",
            "Entries marked {b} include every entry currently marked {a}.",
            "A record enters {b} on the strength of {a} alone.",
            "The next pass places an entry with {a} on the list for {b}.",
        ],
        "r_ifnot": [
            "The exception for entries carrying {a} is that {b} must be recorded as absent.",
            "A record with {a} belongs among those explicitly denied {b}.",
            "Even when a record carries other marks, {a} is enough to rule out {b}.",
            "The clerk must leave a definite refusal of {b} wherever {a} appears.",
            "No record bearing {a} qualifies for {b} under this instruction.",
            "There is a standing exclusion from {b} for any entry already marked {a}.",
        ],
        "r_and": [
            "The additional mark {c} is warranted by the combination of {a} and {b} on one record.",
            "When {a} and {b} occur together on an entry, the next reviewer assigns {c}.",
            "Under this rule, any record with {a} as well as {b} receives {c}.",
            "The joint presence of {a} and {b} puts the record into {c}.",
        ],
        "fact": [
            "In a separate entry, the clerk verifies that {who} has {a}.",
            "The register independently confirms the mark {a} for {who}.",
            "A note from the earlier pass puts {who} in the group {a}.",
            "The supplementary sheet has a confirmed mark {a} beside {who}.",
        ],
    },
    "uk": {
        "r_if": [
            "Позначки {a} достатньо, щоб у тому самому записі з'явилася {b}.",
            "У наступній графі для кожного запису з {a} ставлять {b}.",
            "Записи, на яких уже є {a}, належать також до переліку {b}.",
            "Під час оновлення відомості записи з {a} зараховують і до {b}.",
            "Натрапивши на {a}, черговий вписує {b} у цей самий рядок.",
            "До переліку {b} входять усі записи, що мають {a}.",
            "Самого запису {a} досить, щоб на тій самій картці поставити {b}.",
            "Якщо на картці вже стоїть {a}, для неї оформлюють {b}.",
        ],
        "r_ifnot": [
            "Для рядка, який має {a}, у наступній графі прямо зазначають відсутність {b}.",
            "Картки з {a} належать до тих, яким у {b} явно відмовлено.",
            "Навіть за наявності інших позначок запис {a} однозначно виключає {b}.",
            "У кожному рядку з {a} чергова мусить записати відмову в {b}.",
            "За цією інструкцією жоден запис із {a} не має {b}.",
            "Для всіх карток із {a} діє пряма заборона на {b}.",
        ],
        "r_and": [
            "Поєднання {a} і {b} в одному рядку дає підставу поставити {c}.",
            "Коли {a} та {b} стоять на одній картці, перевіряльник додає {c}.",
            "За наявності обох позначок, {a} і {b}, картка одержує {c}.",
            "Одночасний запис {a} і {b} означає, що картка дістає {c}.",
        ],
        "fact": [
            "На окремому аркуші чергова підтвердила запис {a} для {who}.",
            "У відомості є незалежне підтвердження {a} для {who}.",
            "У примітці з попередньої перевірки {who} належить до групи {a}.",
            "У додатковій відомості навпроти {who} стоїть підтверджена позначка {a}.",
        ],
    },
}


def sha(raw):
    return sha256(raw).hexdigest()


def blob(repo, revision, name):
    return subprocess.check_output(["git","-C",repo,"show",f"{revision}:{name}"])


def records(raw):
    stream = gzip.decompress(raw)
    assert stream.endswith(b"\n")
    return [json.loads(line) for line in stream.splitlines()]


def surfaces(path):
    result = {"en": [], "uk": []}
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key,*forms = map(str.strip,line.split("|"))
        lang,family = key.split("/")
        assert len(forms)==7
        result[lang].append((family,forms))
    assert all(len(v)==16 for v in result.values())
    return result


@dataclass(frozen=True)
class Clause:
    op: str
    args: tuple
    text: str

    def record(self):
        return [self.op,dict(zip(ROLES[self.op],(v.lower() for v in self.args),strict=True))]


def satisfiable(clauses):
    """DPLL with unit propagation over ordinary signed propositional literals."""
    if not clauses:
        return True
    if any(not c for c in clauses):
        return False
    unit = next((next(iter(c)) for c in clauses if len(c)==1),None)
    if unit is None:
        literal = min(min(clauses,key=len),key=abs)
        return any(satisfiable([*clauses,frozenset({choice})]) for choice in (literal,-literal))
    return satisfiable([c-{-unit} for c in clauses if unit not in c])


def independent_answer(statements, question):
    names = sorted({question[1]["trait"]} | {
        fields[role] for _,fields in statements for role in ("trait","trait2","trait3") if role in fields
    })
    ids = {v:i+1 for i,v in enumerate(names)}
    person = question[1]["who"]
    q = ids[question[1]["trait"]]
    formula = []
    for op,fields in statements:
        a = ids[fields["trait"]]
        if op in ("r_fact","r_not"):
            if fields["who"]==person:
                formula.append(frozenset({a if op=="r_fact" else -a}))
        elif op=="r_and":
            formula.append(frozenset({-a,-ids[fields["trait2"]],ids[fields["trait3"]]}))
        else:
            b = ids[fields["trait2"]]
            formula.append(frozenset({-a,b if op=="r_if" else -b}))
    yes = satisfiable([*formula,frozenset({q})])
    no = satisfiable([*formula,frozenset({-q})])
    assert yes or no, "inconsistent source evidence"
    return "unknown" if yes and no else "true" if yes else "false"


def minimum_depth(statements, question):
    who,q = (question[1][k] for k in ("who","trait"))
    seen = {(fields["trait"],op=="r_fact"):0 for op,fields in statements
            if op in ("r_fact","r_not") and fields["who"]==who}
    for level in range(1,len(statements)+1):
        reached = set()
        for op,fields in statements:
            if op in ("r_if","r_ifnot") and (fields["trait"],True) in seen:
                reached.add((fields["trait2"],op=="r_if"))
            if op=="r_and" and all((fields[k],True) in seen for k in ("trait","trait2")):
                reached.add((fields["trait3"],True))
        fresh = reached - seen.keys()
        if not fresh:
            break
        seen.update(dict.fromkeys(fresh,level))
    yes,no = seen.get((q,True)),seen.get((q,False))
    assert yes is None or no is None
    return ("true",yes) if yes is not None else ("false",no) if no is not None else ("unknown",None)


def create_world(d, ordinal, family, forms):
    lang = "en" if ordinal < 16 else "uk"
    uid = (d-2)*32 + ordinal
    rng = random.Random(139110000 + uid)
    assert len(set(LABELS)) == len(LABELS)
    tags = iter(rng.sample(LABELS,40))
    who = STEMS[uid % len(STEMS)] + TAILS[uid // len(STEMS)]
    other = "Bel" + STEMS[(uid+13)%len(STEMS)].lower() + TAILS[(uid//len(STEMS)+1)%len(TAILS)]
    start_yes,start_no,start_open,target = (next(tags) for _ in range(4))
    seed,fact,neg,forward,deny,conj,query = forms
    clauses = []

    def add_fact(who_,a,sign=True):
        phrasing = rng.choice(STYLE[lang]["fact"]) if sign and rng.randrange(3)==0 else fact if sign else neg
        clauses.append(Clause("r_fact" if sign else "r_not",(who_,a),phrasing.format(who=who_,a=a)))

    def rule(op,a,b,c=None,use_family=False):
        default = {"r_if":forward,"r_ifnot":deny,"r_and":conj}[op]
        wording = default if use_family or rng.randrange(3)==0 else rng.choice(STYLE[lang][op])
        clauses.append(Clause(op,(a,b,c) if c else (a,b),wording.format(a=a,b=b,c=c)))

    def chain(first,length,positive,gated):
        gate_at = rng.randrange(length-1) if gated else -1
        if gated:
            permit = next(tags)
            add_fact(who,permit)
        prev = first
        for step in range(length):
            last = step+1==length
            after = target if last else next(tags)
            if step==gate_at:
                rule("r_and", prev, permit, after)
            else:
                rule("r_ifnot" if last and not positive else "r_if",prev,after,use_family=step==0)
            prev = after

    negative_depth = 2+(ordinal+3*(d-2))%8
    mode = (ordinal//8 + negative_depth + d) % 4
    chain(start_yes,d,True,bool(mode & 1))
    chain(start_no,negative_depth,False,bool(mode & 2))
    # Independently stratified distractors: separate entity, disconnected
    # causal paths, blocked negative facts, and an optional dormant shortcut.
    add_fact(other,target,bool((ordinal+d)%2))
    distractor = next(tags)
    add_fact(who,distractor)
    for i in range(1+((ordinal+d)%3)):
        step = next(tags)
        rule("r_ifnot" if i==1 and ordinal%2 else "r_if",distractor,step)
        distractor = step
    if ordinal%3==0:
        a=next(tags)
        add_fact(who,a,False)
        rule("r_ifnot" if d%2 else "r_if",a,target)
    if ordinal%4==0:
        other_status=next(tags)
        add_fact(other,other_status)
        rule("r_if",other_status,next(tags))
    rng.shuffle(clauses)
    insert = rng.randrange(len(clauses)+1)
    world = f"prose256-{lang}-d{d}-{ordinal:02}-{family}"
    profile = dict(affirmative_depth=d, negative_depth=negative_depth,
                   affirmative_conjunction=bool(mode & 1), negative_conjunction=bool(mode & 2))
    question = Clause("q_logic",(who,target),query.format(who=who,a=target))
    variants = [(index,(start_yes,start_no,start_open)[index]) for index in range(3)]
    rng.shuffle(variants)
    out,normalized = [],set()
    for variant,start in variants:
        edited=Clause("r_fact",(who,start),seed.format(who=who,a=start))
        edges=clauses[:insert]+[edited]+clauses[insert:]
        statements=[r.record() for r in edges]
        q=question.record()
        answer=independent_answer(statements,q)
        direct,depth=minimum_depth(statements,q)
        assert answer==direct==("true","false","unknown")[variant]
        assert depth==(d,negative_depth,None)[variant]
        prompt,ends="",[]
        for c in [*edges,question]:
            assert all(re.search(r"\b"+re.escape(a)+r"\b",c.text,re.IGNORECASE) for a in c.args)
            prompt += (" " if prompt else "")+c.text
            if c.op != "q_logic":
                ends.append(len(prompt.encode()))
        question_end=len(prompt.encode())
        prompt += "\nAnswer:" if lang=="en" else "\nВідповідь:"
        normalized.add(prompt.replace(edited.text,seed.format(who=who,a="{switch}"),1))
        formal="; ".join(f"{op}({', '.join(fields.values())})" for op,fields in [*statements,q])
        out.append(dict(id=f"{world}-{variant+1}",world_id=world,language=lang,subject="logic",split="train",
                        prompt=prompt,statement_ends=ends,question_end=question_end,statements=statements,
                        question=q,answer=answer,formal=f"{formal} => {answer}.",surface_family=f"{lang}/{family}",
                        edit_statement=insert,proof_depth=depth,graph_profile=profile))
    assert len(normalized)==1
    return out


def normalized_signature(row):
    """Full prompt with only annotated operand strings blanked."""
    if "prompt" not in row or row.get("subject")!="logic":
        return None
    text=row["prompt"].casefold()
    names=set()
    for match in re.finditer(r"\b(?:r_fact|r_not|r_and|r_if|r_ifnot|q_logic)\(([^()]*)\)",row.get("formal","")):
        names.update(v.casefold().strip() for v in match[1].split(",") if v.strip())
    if names:
        parts=sorted(names,key=lambda n:(-len(n),n))
        text=re.sub(r"(?<!\w)(?:"+"|".join(map(re.escape,parts))+r")(?!\w)","#",text)
    return " ".join(text.split())


def field(rows,key):
    return {r[key] for r in rows if r.get(key)}


def audit_disjoint(left, right):
    assert all(not field(left,k).intersection(field(right,k)) for k in ("id","world_id","prompt","formal"))
    a={p for r in left if (p:=normalized_signature(r))}
    b={p for r in right if (p:=normalized_signature(r))}
    assert not a.intersection(b)


def build(args):
    choices=surfaces(HERE/"surfaces.txt")
    output=[]
    for d,k in product(range(2,10),range(32)):
        lang="en" if k<16 else "uk"
        family,forms=choices[lang][k%16]
        output.extend(create_world(d,k,family,forms))
    worlds={r["world_id"]:r["graph_profile"] for r in output}
    assert len(worlds)==256 and len({tuple(v.values()) for v in worlds.values()})==256
    assert len(output)==768 and len(field(output,"prompt"))==len(field(output,"id"))==768
    shape_balance=Counter(
        (r["language"],r["graph_profile"]["affirmative_conjunction"],r["graph_profile"]["negative_conjunction"])
        for r in output[::3]
    )
    assert all(shape_balance[lang,a,b]==32 for lang,a,b in product(("en","uk"),(False,True),(False,True)))
    balance=Counter((r["language"],r["answer"]) for r in output)
    assert all(balance[lang,k]==128 for lang,k in product(("en","uk"),("true","false","unknown")))
    held_count={}
    previous=json.loads(blob(args.repo,PIN_531,PATH_531+"/data/MANIFEST.json"))
    for name,pin in sorted(previous["excluded_held"].items()):
        raw=blob(args.repo,pin["commit"],pin["repo_path"])
        assert sha(raw)==pin["sha256"]
        held=records(raw)
        assert len(held)==pin["rows"]
        audit_disjoint(output,held)
        held_count[name]=pin
    source527=json.loads(blob(args.repo,PIN_527,PATH_527+"/data/MANIFEST.json"))
    prefix = b"".join(blob(args.repo,source527["base_commit"],name) for name,_ in source527["base_members"])
    assert sha(prefix)==source527["baseline_sha256"]
    fixed527=prefix+blob(args.repo,PIN_527,PATH_527+"/data/train.jsonl.gz")
    assert sha(fixed527)==source527["candidate_sha256"]
    transfer=previous["transfer"]
    fixed531=(fixed527+blob(args.repo,transfer["commit"],transfer["path"])+
              blob(args.repo,PIN_531,PATH_531+"/data/prose-train.jsonl.gz"))
    assert sha(fixed531)==previous["candidate"]["sha256"]==BASE_HASH and len(records(fixed531))==41458
    audit_disjoint(output,records(fixed531))
    payload=gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
                                  for r in output).encode(),mtime=0)
    joined=fixed531+payload
    assert len(records(joined))==42226
    report=dict(split="train", base_531=dict(commit=PIN_531,digest=BASE_HASH,rows=41458),
                generated_member=dict(rows=len(output),sha256=sha(payload),worlds=len(worlds),
                                      surface_families=len(field(output,"surface_family")),
                                      distinct_graph_profiles=256),
                candidate=dict(sha256=sha(joined),rows=42226,catalog_registered=False),
                independent_sat_oracle_rows=len(output),
                authored_surface_file_sha256=sha((HERE/"surfaces.txt").read_bytes()),
                language_label={"|".join(k):v for k,v in sorted(balance.items())},
                proof_depth=dict(Counter(str(r["proof_depth"]) for r in output)),
                conjunction_shapes_by_language={f"{lang}/{int(a)}{int(b)}":count
                                                for (lang,a,b),count in sorted(shape_balance.items())},
                held_audit=held_count,exact_prompt_id_world_formal_and_normalized_prompt_overlap=0)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"train.jsonl.gz").write_bytes(payload)
    (args.out/"MANIFEST.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    if args.private_bank:
        args.private_bank.mkdir(parents=True,exist_ok=False)
        (args.private_bank/"train.jsonl.gz").write_bytes(joined)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--repo",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--private-bank",type=Path)
    build(cli.parse_args())
