"""Deterministic synthetic output perturbations; no model inference or new rows."""
import argparse
from collections import defaultdict
import json
from audit import Panel, PANELS, summarize, verify_sources

# name: (first_valid, first_correct, whole_correct, tail, clean_stop)
EXPECTED = {
    "gold_eos": (True,True,True,"none",True),
    "gold_delimiter": (True,True,True,"none",True),
    "gold_length": (True,True,True,"none",False),
    "gold_unknown": (True,True,True,"none",False),
    "repeat_inline": (True,True,False,"repeat",True),
    "repeat_length": (True,True,False,"repeat",False),
    "gold_then_wrong": (True,True,False,"conflict",True),
    "wrong_then_gold": (True,False,False,"conflict",True),
    "gold_then_unparsed": (True,True,False,"unparsed",True),
    "gold_wrong_unparsed": (True,True,False,"conflict_and_unparsed",False),
    "wrong_complete": (True,False,False,"none",True),
    "malformed": (False,False,False,"none",True),
    "empty_length": (False,False,False,"none",False),
}


def variants(gold, wrong):
    return {
        "gold_eos": (gold,"eos"),
        "gold_delimiter": (gold,"delimiter"),
        "gold_length": (gold,"length"),
        "gold_unknown": (gold,"unknown"),
        "repeat_inline": (gold+" "+gold,"eos"),
        "repeat_length": (gold+"\n"+gold,"length"),
        "gold_then_wrong": (gold+"\n"+wrong,"eos"),
        "wrong_then_gold": (wrong+"\n"+gold,"eos"),
        "gold_then_unparsed": (gold+"\n@@@","eos"),
        "gold_wrong_unparsed": (gold+"\n"+wrong+"\n@@@","length"),
        "wrong_complete": (wrong,"eos"),
        "malformed": ("@@@","eos"),
        "empty_length": ("","length"),
    }


def run(name):
    verify_sources()
    p = Panel(name)
    rows = p.rows(["dev","test"])
    wrong = p.wrong_texts(rows)
    whole = "v2_whole" if name == "retention" else "structured_whole"
    results = defaultdict(list)
    strata = defaultdict(list)
    groups = defaultdict(list)
    for r in rows:
        for case,(raw,reason) in variants(p.gold_text(r),wrong[r["id"]]).items():
            q = p.judge(r,raw,reason)
            actual = (q["first_valid"],q["first_correct"],q[whole],q["tail"],q["clean_stop"])
            if actual != EXPECTED[case]:
                raise AssertionError((r["id"],case,raw,actual,EXPECTED[case]))
            if name == "retention":
                assert q["strict_whole"] == q["v1_whole"] == q["v2_whole"] == EXPECTED[case][2]
            assert q["length_stop"] == (reason=="length")
            assert q["finish_reason"] == reason
            assert q["whole_correct_and_clean"] == (EXPECTED[case][2] and EXPECTED[case][4])
            assert q["first_correct_and_clean"] == (EXPECTED[case][1] and EXPECTED[case][4])
            if case == "empty_length":
                assert q["content"] == "empty"
            if case == "malformed":
                assert q["content"] == "unparsed"
            results[case].append(q)
            strata[(case,r["split"],r["language"])].append(q)
            groups[(case,r.get("group_id",r.get("group")))].append(q)
    return dict(panel=name,source_rows=len(rows),synthetic_outputs=sum(map(len,results.values())),
                cases={k:summarize(v) for k,v in sorted(results.items())},
                by_split_language={"|".join(k):summarize(v) for k,v in sorted(strata.items())},
                group_checks={
                    case:dict(groups=len(sets),
                              all_first_correct=sum(all(q["first_correct"] for q in qs) for qs in sets),
                              all_whole_correct=sum(all(q[whole] for q in qs) for qs in sets))
                    for case in sorted(EXPECTED)
                    for sets in [[v for k,v in groups.items() if k[0]==case]]})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=PANELS)
    args = p.parse_args()
    print(json.dumps(run(args.panel),indent=2,sort_keys=True))
