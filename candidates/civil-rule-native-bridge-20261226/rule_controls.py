"""Synthetic controls; native read via real pinned C++23 grader."""
from pathlib import Path
import argparse,json
from rule_bridge import RuleDev,GOLD,native_read,grade_arm,summarize,compare,bridge

CASES=("gold","missing_means_unknown","count_permutation","contradictory_suffix","foreign_language","uk_transliteration")
def control(d,kind):
    out={}
    for r in d.rows:
        i=r["id"];a=r["answer"];raw=a
        m=d.groups[r["group_id"],r["language"]]
        if kind=="missing_means_unknown" and r["world"]=="partial_decided":raw="unknown" if r["language"]=="en" else "невідомо"
        if kind=="count_permutation" and r["world"]=="perm_b":raw=m["perm_a"]["answer"]
        if kind=="contradictory_suffix":raw=a+"\n"+({"yes":"no","no":"yes","unknown":"yes","так":"ні","ні":"так","невідомо":"так"}[a])
        if kind=="foreign_language":raw={"yes":"так","no":"ні","unknown":"невідомо","так":"yes","ні":"no","невідомо":"unknown"}[a]
        if kind=="uk_transliteration" and a=="невідомо":raw="nevidomo"
        out[i]=dict(id=i,output=raw,finish_reason="unknown")
    return out

def run(directory):
    d=RuleDev();fixture=d.verify_lab(directory)
    try:bridge.lab_arms(bridge.read_json(Path(directory)/"partial-fixture.json"),d.rows)
    except ValueError as e:assert "incomplete or foreign receipt" in str(e)
    else:raise AssertionError("partial fixture accepted")
    raw={k:control(d,k) for k in CASES}
    reads=native_read([raw[k][i]["output"] for k in CASES for i in d.by],directory)
    graded={k:grade_arm(d,raw[k],dict(zip(d.by,reads[n*224:(n+1)*224]))) for n,k in enumerate(CASES)}
    out={k:summarize(d,g) for k,g in graded.items()}
    assert out["gold"]["native_correct"]["rows"]==[224,224]
    assert out["missing_means_unknown"]["native_correct"]["rows"]==[192,224]
    assert out["missing_means_unknown"]["native_correct"]["pairs"]["missing_partial_decided"]==[0,32]
    assert out["count_permutation"]["native_correct"]["rows"]==[204,224]
    assert out["count_permutation"]["native_correct"]["pairs"]["permutation_asymmetric"]==[0,20]
    assert out["count_permutation"]["native_correct"]["pairs"]["permutation_symmetric"]==[12,12]
    assert out["contradictory_suffix"]["native_correct"]["rows"]==[224,224]
    assert out["contradictory_suffix"]["whole_correct"]["rows"]==[0,224]
    assert out["foreign_language"]["native_correct"]["rows"]==[224,224]
    assert out["foreign_language"]["whole_correct"]["rows"]==[0,224]
    uk_unknown=sum(r["answer"]=="невідомо" for r in d.rows)
    assert out["uk_transliteration"]["native_correct"]["rows"]==[224-uk_unknown,224]
    return dict(fixture=fixture,evidence_kind="synthetic_only",synthetic_outputs=224*len(CASES),
                partial_fixture_rejected=True,cases=out,
                comparison=compare(d,graded["gold"],graded["count_permutation"])["paired"]["native_correct"]["world_pairs"])

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--lab-dir",required=True);a=p.parse_args()
    print(json.dumps(run(a.lab_dir),sort_keys=True,indent=2))
