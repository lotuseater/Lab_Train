"""Validate both families and issue a row-only disposition delta."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import importlib.util
import json
import sys

report,source,grades,result,filtered=map(Path,sys.argv[1:])
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
check=load("checker",report/"check-sheet-grades.py")
prefilter=load("filtering",report/"auto-1211/filter-ukrainian.py")
evidence=report/"confirmatory-ukrainian-1334"
primary=grades/"primary/verified"
second=grades/"second/verified"
out=check.check_confirmatory(report,source,primary,second,False,evidence)
topic=out["topics"]["ukrainian"]
assert topic["received"]==topic["independent_received"]==topic["all_paired_agreement"]["paired"]==300
assert not out["missing_primary"] and not out["missing_agreement"] and out["reserve_B"]=="closed"
result.mkdir()
(result/"paired-check.json").write_bytes(check.canonical(out)+b"\n")

manifest=json.loads((filtered/"filter-receipt.json").read_bytes())
keep=(filtered/"ukrainian.keep.tsv").read_bytes()
assert check.sha(keep)==manifest["artifacts"]["ukrainian.keep.tsv"]["sha256"]
before=dict(line.split("\t") for line in keep.decode().splitlines())
index={row["row_hash"]:row for row in check.rows(evidence/"sample-A-index.jsonl")}
p,g=({record["row_hash"]:record for file in directory.rglob("*.grades.jsonl") for record in check.rows(file)}
     for directory in (primary,second))
assert index.keys()==p.keys()==g.keys()
delta=[]
for key in topic["A_row_hashes"]:
    row=index[key]
    ident=row["id"]
    assert before[ident]==row["population_row_sha256"]
    pair=(p[key]["grade"],g[key]["grade"])
    state,reason=prefilter.row_disposition("passed",None,pair)
    delta.append({"id":ident,"row_hash":key,"row_sha256":before[ident],"origin":row["origin"],
                  "primary":pair[0],"secondary":pair[1],"score":check.verdict(key,p,g,{}),
                  "status":state,"reason":reason})
changes=[r for r in delta if r["status"]!="candidate"]
change_ids={r["id"] for r in changes}
kept=b"".join(f"{ident}\t{digest}\n".encode() for ident,digest in sorted(before.items()) if ident not in change_ids)
new_delta=b"".join(check.canonical(r)+b"\n" for r in delta)
(result/"paired-row-dispositions.jsonl").write_bytes(new_delta)
(result/"ukrainian.keep-after-A.tsv").write_bytes(kept)
counts=defaultdict(Counter)
for status in delta:
    counts[status["origin"]][status["status"]]+=1
summary={"frame_receipt_sha256":out["frame_receipt_sha256"],"sample_A_sha256":topic["A_sha256"],
         "grade_receipt_sha256":check.sha((grades/"manifest.json").read_bytes()),
         "paired_check_sha256":check.sha((result/"paired-check.json").read_bytes()),
         "row_dispositions_sha256":check.sha(new_delta),"retained_candidate_sha256":check.sha(kept),
         "candidate_rows_before":len(before),"candidate_rows_after":len(before)-len(changes),
         "scored_wrong":topic["wrong"],"status":topic["status"],"reserve_B":"closed",
         "sources":[{"origin":r["origin"],"filtered_candidates":r["candidate"],
                     "sample_dispositions":dict(counts[r["origin"]]),
                     "retained_candidates":r["candidate"]-counts[r["origin"]]["row-failed"]-counts[r["origin"]]["review-pending"]}
                    for r in manifest["sources"]]}
(result/"result-receipt.json").write_bytes(check.canonical(summary)+b"\n")
print(json.dumps({"wrong":topic["wrong"],"status":topic["status"],"candidate_rows_after":summary["candidate_rows_after"]}))
