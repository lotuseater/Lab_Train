"""Repeat the frozen #465 anchor audit without changing points or source masks."""
import argparse
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

from PIL import Image, ImageChops

from pack import encode


def audit(script, v1, v2):
    spec=spec_from_file_location("frozen_465_pack",script)
    pilot=module_from_spec(spec)
    spec.loader.exec_module(pilot)
    roots={"real-photo-referents-v1":v1,"real-photo-referents-v2":v2}
    result=defaultdict(list)
    for photo in json.loads(script.with_name("sources.json").read_text())["photos"]:
        masks={}
        for target in photo["targets"]:
            path=roots[photo["dir"]]/target["mask"]
            if pilot.digest(path)!=target["sha256"]:
                raise ValueError("pilot asset pin mismatch")
            masks[target["id"]]=Image.open(path).convert("L")
        for target in photo["targets"]:
            key=target["id"]
            mask=masks[key]
            others=Image.new("L",mask.size)
            for alternative,m in masks.items():
                if alternative!=key:
                    others=ImageChops.lighter(others,m)
            point,_=pilot.point_on(mask,others,target["point"])
            for grid in (24,32,48,64):
                _,iou,restored=encode(mask,grid)
                result[f"{photo['split']}/{grid}"].append((iou,bool(restored.getpixel(pilot.pixel(point,mask.size))),key))
    return {k:{"mean":sum(i for i,_,_ in v)/len(v),"min":min(i for i,_,_ in v),"hits":sum(h for _,h,_ in v),
              "total":len(v),"anchor_misses":[i for _,h,i in v if not h],"under_0_72":[i for c,_,i in v if c<.72]}
            for k,v in result.items()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("pilot_pack_py","v1_data","v2_data"):
        parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    print(json.dumps(audit(a.pilot_pack_py,a.v1_data,a.v2_data),sort_keys=True,indent=2))
