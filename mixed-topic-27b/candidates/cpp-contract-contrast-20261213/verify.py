"""Compile only source regenerated from the trusted original generator; never arbitrary candidate text."""
import collections, hashlib, json, pathlib, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parent
def run():
    p=ROOT/"train.jsonl"
    data=p.read_bytes()
    # Source-to-data binding: reject modifications before invoking the compiler.
    generated=subprocess.check_output(["node",str(ROOT/"generate.cjs")],timeout=15)
    if data!=generated: raise ValueError("data does not match trusted generator")
    rows=[json.loads(line) for line in data.splitlines()]
    assert len(rows)==960 and len({r["id"] for r in rows})==960
    assert len({r["prompt"] for r in rows})==960
    groups=collections.defaultdict(list)
    for r in rows: groups[r["group_id"]].append(r)
    assert len(groups)==120
    for rr in groups.values():
        for lang in ("en","uk"):
            q=[r for r in rr if r["lang"]==lang]
            assert len(q)==4 and sum(r["answer"]["match"] for r in q)==2
            for field in ("variant","case"):
                for k in (0,1):
                    m=[r for r in q if r[field]==k]
                    assert len(m)==2 and m[0]["answer"]["match"] != m[1]["answer"]["match"]
    # One executable for the 480 semantic cases and independent repairs.
    # Restrict execution to our trusted generated function bodies and literal inputs.
    source=["#include <vector>", "#include <algorithm>", "#include <iostream>"]
    codes={}
    calls=[]
    for r in rows:
        a=r["args"];f=r["family"]
        if f=="range": expected=int(a[0] in range(a[1],a[2]))
        elif f=="clamp": expected=sorted(a)[1]
        elif f=="slice-sum": expected=sum(x for i,x in enumerate(a[0]) if a[1]<=i<a[2])
        elif f=="equal-count": expected=a[0].count(a[1])
        elif f=="nearest-quotient": expected=min(range(1001),key=lambda k:(abs(a[0]-k*a[1]),-k))
        else: raise ValueError(f)
        assert r["answer"]["expected"]==expected
        assert r["answer"]["match"]==(r["answer"]["actual"]==expected)
        assert r["code"] in r["prompt"] and r["call"] in r["prompt"]
        if r["lang"]!="en": continue
        repair=r["code"].split(" { ",1)[0]+" { "+r["repair"]+" }"
        names=[]
        for code in (r["code"],repair):
            if code not in codes:
                name="fn"+str(len(codes));codes[code]=name
                source.append(code.replace(" f("," "+name+"(",1))
            names.append(codes[code])
        calls.append((r,names))
    source.append("int main(){")
    for r,(a,b) in calls:
        arg=r["call"][1:]
        source.append(f"std::cout << {a}{arg} << ' ' << {b}{arg} << '\\n';")
    source.append("}")
    with tempfile.TemporaryDirectory() as td:
        cpp=pathlib.Path(td)/"verify.cpp"; exe=pathlib.Path(td)/"verify"
        cpp.write_text("\n".join(source),encoding="utf-8")
        subprocess.run(["g++","-std=c++17","-O1","-Wall","-Wextra","-fsanitize=undefined","-fno-sanitize-recover=all",str(cpp),"-o",str(exe)],check=True,timeout=60)
        out=subprocess.check_output([str(exe)],timeout=10,text=True).splitlines()
    assert len(out)==len(calls)==480
    for (r,_),line in zip(calls,out):
        got,repaired=map(int,line.split())
        assert got==r["answer"]["actual"] and repaired==r["answer"]["expected"],r["id"]
    print(json.dumps({"rows":len(rows),"groups":len(groups),"compiled_semantic_cases":len(calls),"sha256":hashlib.sha256(data).hexdigest(),"result":"PASS"}))
if __name__=="__main__":run()
