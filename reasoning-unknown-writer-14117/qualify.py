"""Validate the candidate and build equal-dose bilingual writer control arms."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import json
import subprocess

from tokenizers import Tokenizer
from build import digest,load,verify,encode

PIN="fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
HERE=Path(__file__).resolve().parent


def tokens_and_native(pack,cxx,native_token,token_dirs):
    raw=(pack/"train.jsonl.gz").read_bytes()
    rows=load(raw)
    cases=[r["prompt"] for r in rows]+[" "+r["answer"] for r in rows]
    input_="".join(json.dumps({"prompt":s},ensure_ascii=False)+"\n" for s in cases)
    common=None
    reader={}
    for slot,path in zip(("2b","9b"),token_dirs,strict=True):
        pin=(path/"tokenizer.json").read_bytes()
        assert digest(pin)==PIN
        t=Tokenizer.from_str(pin.decode())
        result=subprocess.run([native_token.resolve(),path.resolve()],input=input_,text=True,
                               capture_output=True,check=True)
        ids=[json.loads(s) for s in result.stdout.splitlines()]
        assert ids==[t.encode(s,add_special_tokens=False).ids for s in cases]
        assert [t.decode(i,skip_special_tokens=False) for i in ids]==cases
        assert common is None or common==ids
        common=ids
        assert set(map(len,ids[len(rows):]))=={1}
        for ans in ("true","false","unknown"):
            assert t.encode(" "+ans+"\n",add_special_tokens=False).ids==t.encode(" "+ans,add_special_tokens=False).ids+t.encode("\n",add_special_tokens=False).ids
        # The shared audit runs the exact interpreter on subsequent streams.
        run=subprocess.run([cxx.resolve(),path.resolve(),pack.resolve()/"train.jsonl.gz",
                            pack.resolve()/"train.jsonl.gz"],text=True,capture_output=True)
        (pack/f"native-{slot}.err").write_text(run.stderr)
        assert run.returncode==0
        valid=json.loads(run.stdout.splitlines()[-1])
        assert valid["valid_rows"]==valid["formal_oracle_rows"]==768
        assert not valid["skipped"] and valid["incorrect_hint_fields"]==0
        reader[slot]=valid
    p=common[:len(rows)]
    assert len({tuple(x) for x in p})==len(rows)
    return {r["id"]:len(seq) for r,seq in zip(rows,p,strict=True)},reader


def arm_group(group,flip):
    sample={(r["language"],r["answer"]):r for r in group}
    pair=group[0]["pair"]
    duplicate=("true","false")[pair%2]
    opposite="false" if duplicate=="true" else "true"
    extra_for="uk" if flip else "en"
    return [sample[lang,ans] for lang in ("en","uk") for ans in
            (duplicate,"unknown" if lang==extra_for else opposite)]


def match(rows,lengths):
    worlds=verify(rows)
    pairings=defaultdict(list)
    prepared={}
    for world,group in worlds.items():
        key=(group[0]["surface_family"].split("/")[1],group[0]["pair"])
        a,b=[arm_group(group,flip) for flip in (False,True)]
        deltas=tuple(sum(lengths[r["id"]] for r in b if r["language"]==lang)-
                     sum(lengths[r["id"]] for r in a if r["language"]==lang) for lang in ("en","uk"))
        prepared[world]=(a,b,deltas)
        pairings[key].append(world)
    # Switch exactly one whole world out of each same-family, same-dup-label pair.
    # Choose the orientation minimizing the aggregate token change in each language.
    frontier={(0,0):()}
    for name,pair in sorted(pairings.items()):
        assert len(pair)==2
        possible={}
        for tally,history in frontier.items():
            for world in sorted(pair):
                delta=prepared[world][2]
                total=tuple(a+b for a,b in zip(tally,delta,strict=True))
                possible.setdefault(total,(*history,world))
        if len(possible)>12000:
            possible=dict(sorted(possible.items(),key=lambda kv:(sum(map(abs,kv[0])),max(map(abs,kv[0])),kv[0]))[:12000])
        frontier=possible
    best=min(frontier,key=lambda total:(sum(map(abs,total)),max(map(abs,total)),total))
    chosen=set(frontier[best])
    assert len(chosen)==64
    control,spread=[],[]
    grouped=[]
    for world,(a,b,_) in sorted(prepared.items()):
        chosen_rows=b if world in chosen else a
        assert Counter(r["formal"] for r in a)==Counter(r["formal"] for r in chosen_rows)
        assert Counter(r["language"] for r in a)==Counter(r["language"] for r in chosen_rows)=={"en":2,"uk":2}
        control.extend(a)
        spread.extend(chosen_rows)
        grouped.append(dict(world=world,en_only_ids=[r["id"] for r in a],
                            bilingual_ids=[r["id"] for r in chosen_rows]))
    assert len(control)==len(spread)==512
    assert Counter(r["answer"] for r in control)==Counter(r["answer"] for r in spread)
    return control,spread,grouped,best


def qualify(args):
    pack=args.pack
    rows=load((pack/"train.jsonl.gz").read_bytes())
    lengths,reader=tokens_and_native(pack,args.cxx,args.native_token,(args.b2,args.b9))
    mono,bi,pairs,delta=match(rows,lengths)
    report={}
    for label,arm in (("unknown_en_only",mono),("unknown_bilingual",bi)):
        labels=Counter(f"{r['language']}/{r['answer']}" for r in arm)
        plain=Counter()
        for r in arm:
            plain[r["language"]]+=lengths[r["id"]]
        if label=="unknown_en_only":
            assert labels["en/unknown"]==128 and labels["uk/unknown"]==0
        else:
            assert labels["en/unknown"]==labels["uk/unknown"]==64
        report[label]=dict(rows=512,worlds=128,cells=labels,prompt_tokens=plain,base_answer_tokens=512,
                           with_one_newline_token=1024)
    (pack/"WRITER-MATCH.json").write_text(json.dumps(pairs,separators=(",",":"),sort_keys=True)+"\n")
    receipt=dict(native_reader=reader,tokenizer_pin=PIN,roundtrip_rows=768,prompt_id_collisions=0,
                 all_answers_one_base_token=True,equally_one_optional_newline_token=True,
                 prompt_range=[min(lengths.values()),max(lengths.values())],
                 writer_match=report,match_prompt_delta=dict(zip(("en","uk"),delta,strict=True)))
    (pack/"QUALIFICATION.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("pack","cxx","native_token","b2","b9"):
        p.add_argument(f"--{name.replace('_','-')}",type=Path,required=True)
    qualify(p.parse_args())
