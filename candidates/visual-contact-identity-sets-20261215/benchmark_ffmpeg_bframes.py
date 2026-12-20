#!/usr/bin/env python3
"""B-frame/GOP-boundary extension; reuses #125 benchmark hash/PTS/decode primitives."""
import argparse, json, shutil, subprocess, tempfile, time
from decimal import Decimal
from pathlib import Path
from benchmark_ffmpeg_frames import W,H,FPS,N,run,hashes,validate,versions,aggregate_events,decode,parse_pts,decoder_event_count

GOP=60
TARGETS=(59,60,61,119,120,121)

def validate_profile_metadata(frames, key_indices):
    b_indices=[i for i,f in enumerate(frames) if f.get("pict_type")=="B"]
    if not b_indices: raise ValueError("B-frame profile contains no B pictures")
    if not {0,60,120}.issubset(set(key_indices)):
        raise ValueError(f"expected GOP keyframes at 0/60/120, got {key_indices}")
    return b_indices

def probe(path):
    raw=run(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
             "stream=time_base,width,height,codec_name:frame=best_effort_timestamp,pict_type,key_frame",
             "-show_frames","-of","json",str(path)]).stdout
    doc=json.loads(raw); streams=doc.get("streams",[]); frames=doc.get("frames",[])
    if len(streams)!=1: raise ValueError("ffprobe did not return exactly one video stream")
    tb=tuple(map(int,streams[0]["time_base"].split("/")))
    if min(tb)<=0: raise ValueError("invalid ffprobe time_base")
    if len(frames)!=N: raise ValueError(f"ffprobe saw {len(frames)} frames, expected {N}")
    key_indices=[i for i,f in enumerate(frames) if f.get("key_frame")==1]
    b_indices=validate_profile_metadata(frames,key_indices)
    pts=[(int(f["best_effort_timestamp"]),tb) for f in frames]
    if len(set(pts))!=N: raise ValueError("ffprobe presentation timestamps are not unique")
    return {"codec":streams[0]["codec_name"],"time_base":tb,"b_frame_count":len(b_indices),
            "b_frame_indices_0_based":b_indices,"keyframe_indices_0_based":key_indices,"pts":pts}

def pts_seconds(pts):
    ticks,(num,den)=pts
    return format(Decimal(ticks)*Decimal(num)/Decimal(den),".12f")

def decode_pts(path, pts):
    cmd=["ffmpeg","-hide_banner","-loglevel","info","-debug_ts","-copyts","-threads","1",
         "-ss",pts_seconds(pts),"-i",str(path),"-an","-vf","showinfo","-fps_mode","passthrough",
         "-frames:v","1","-f","rawvideo","-pix_fmt","yuv420p","pipe:1"]
    p=run(cmd); log=p.stderr.decode("utf-8","replace")
    return hashes(p.stdout),parse_pts(log),decoder_event_count(log)

def benchmark(tmp):
    source=tmp/"source.nut"
    run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i",
         f"testsrc2=size={W}x{H}:rate={FPS}","-frames:v",str(N),"-c:v","rawvideo","-pix_fmt","yuv420p",str(source)])
    path=tmp/"bframes-gop60.mkv"
    run(["ffmpeg","-hide_banner","-loglevel","error","-i",str(source),"-frames:v",str(N),"-an",
         "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p",
         "-g",str(GOP),"-keyint_min",str(GOP),"-sc_threshold","0","-bf","3","-threads","1",str(path)])
    meta=probe(path)
    # Never compare lossy output to the zero-B or source encode. Reference this file only.
    ref_hashes,ref_pts,ref_events=decode(path)
    if len(ref_hashes)!=N or len(ref_pts)!=N: raise ValueError("full decode did not emit all reference frames")
    if ref_pts!=meta["pts"]: raise ValueError("ffprobe and full-decode presentation PTS disagree")
    selected=[]; observations=[]
    for index in TARGETS:
        expected_pts=ref_pts[index]
        started=time.perf_counter(); hs,ps,events=decode_pts(path,expected_pts); elapsed=time.perf_counter()-started
        validate([index],hs,ps,ref_hashes,ref_pts)
        selected.append({"target_index_0_based":index,"target_pts_ticks":expected_pts[0],
                         "target_time_base":list(expected_pts[1]),"sha256":hs[0],"matched_full_decode":True})
        observations.append({"target_index_0_based":index,"requested_frames":1,"emitted_frames":len(hs),
                              "requested_frames_found":len(hs),"decoder_output_events":aggregate_events([events]),
                              "elapsed_seconds":elapsed})
    return {"schema":"ffmpeg-bframes-gop-boundary-v1","status":"complete","versions":versions(),
            "profile":{"codec":"libx264","rate_control":"lossy CRF 18","gop":GOP,"bf_requested":3,
                       "ffprobe_b_frame_count":meta["b_frame_count"],"ffprobe_b_frame_indices_0_based":meta["b_frame_indices_0_based"],
                       "ffprobe_keyframe_indices_0_based":meta["keyframe_indices_0_based"],"file_bytes":path.stat().st_size},
            "reference":{"kind":"full decode of this exact lossy file","frames":len(ref_hashes),
                         "pts_time_base":list(ref_pts[0][1]),"decoder_output_events":aggregate_events([ref_events])},
            "targets_before_on_after_gop_boundaries":selected,"exact_pts_seek_observations":observations,
            "preview_build_cost":"not_measured","timing_note":"single-run diagnostic only; no speedup claim"}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path,default=Path("ffmpeg_bframes_benchmark.json")); a=ap.parse_args()
    missing=[x for x in ("ffmpeg","ffprobe") if not shutil.which(x)]
    if missing:
        result={"schema":"ffmpeg-bframes-gop-boundary-v1","status":"unavailable","reason":"missing: "+", ".join(missing)}; code=0
    else:
        try:
            with tempfile.TemporaryDirectory(prefix="ffmpeg-bframes-") as d: result=benchmark(Path(d))
            code=0
        except (subprocess.CalledProcessError,ValueError,OSError,KeyError) as e:
            result={"schema":"ffmpeg-bframes-gop-boundary-v1","status":"unavailable","reason":str(e)}; code=2
    a.output.write_text(json.dumps(result,indent=2)+"\n"); print(json.dumps(result,indent=2)); return code
if __name__=="__main__": raise SystemExit(main())
