"""Opt-in local repair trial only; never modifies the Lab source or registered metric."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
from native_audit import verify,receipt_raw,native_reads,control,CASES,FIXTURE
ROOT=Path(__file__).resolve().parent
SOURCE="tools/lab-native/programs/eval_panel.cpp"
BEGIN='            // one member, named answer, once (a repeated key is refused: count the key\'s occurrences in the text)'
END='            const auto* a = j.find("answer");'
PREDICATE='j.members.size() == 1 && keys == 1 && a &&'
def trial(lab,probe):
    keys,panel,nk,pins=verify(lab)
    original=(lab/SOURCE).read_text()
    a=original.index(BEGIN);b=original.index(END,a)
    if original.count(BEGIN)!=1 or original.count(PREDICATE)!=1:raise ValueError("patch anchor")
    patched=(original[:a]+original[b:]).replace(PREDICATE,'j.members.size() == 1 && a &&')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);(t/"eval_panel.cpp").write_text(patched)
        binary=t/"probe"
        subprocess.run(["g++","-std=c++23","-O2","-I"+str(t),"-I"+str(lab/"tools/lab-native/include"),"-I"+str(lab/"tools/lab-nn/include"),str(ROOT/"native_format_probe.cpp"),"-o",str(binary)],check=True)
        inputs={case:{k["id"]:control(k,case) for k in keys} for case in CASES}
        inputs.update({"fixture_"+k:v for k,v in receipt_raw(lab/FIXTURE,panel,nk).items()})
        results={}
        for case,raw in inputs.items():
            x=native_reads(probe,keys,raw);y=native_reads(binary,keys,raw)
            diff=[i for i in x if x[i]!=y[i]]
            results[case]={"rows":len(x),"changed":len(diff),"strict_before":sum(v["strict"] for v in x.values()),"strict_after":sum(v["strict"] for v in y.values())}
            if case=="escaped_key":
                assert len(diff)==24 and all(not x[i]["strict"] and y[i]["strict"] for i in diff)
            else:assert not diff,case
    return {"kind":"local alternative native code trial, not merged into Lab","original_git_blob":pins[SOURCE],"modified_source_sha256":hashlib.sha256(patched.encode()).hexdigest(),"results":results}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--lab-root",type=Path,required=True);ap.add_argument("--probe",type=Path,required=True);a=ap.parse_args()
    print(json.dumps(trial(a.lab_root.resolve(),a.probe.resolve()),sort_keys=True,separators=(",",":")))
