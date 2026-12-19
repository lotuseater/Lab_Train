#!/usr/bin/env python3
"""Offline FFmpeg emitted-frame benchmark; no models or external media."""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
W,H,FPS,N=320,240,30,180
CASES={"near":[73,74],"far":[73,149]}
SHOWINFO=re.compile(r"showinfo.*? n:\s*(\d+).*?pts:\s*(-?\d+).*?pts_time:([\d.]+)")
TIME_BASE=re.compile(r"config in time_base:\s*(\d+)/(\d+)")
DECODER=re.compile(r"decoder ->")
def run(cmd):
    return subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
def hashes(raw):
    size=W*H*3//2
    if len(raw)%size: raise ValueError("partial raw frame")
    return [hashlib.sha256(raw[i:i+size]).hexdigest() for i in range(0,len(raw),size)]
def aggregate_events(values):
    """A total is known only when every process produced an observable count."""
    if not values or any(value is None for value in values):
        return {"value":None,"status":"not_observed"}
    return {"value":sum(values),"status":"observed"}
def validate(requested,hs,pts,refh,refp):
    if len(hs)!=len(pts): raise ValueError("emitted hash/PTS count mismatch")
    if len(hs)!=len(requested): raise ValueError(f"requested {len(requested)} frames, emitted {len(hs)}")
    for j,i in enumerate(requested):
        if i<0 or i>=len(refh): raise ValueError(f"requested frame out of range: {i}")
        if hs[j]!=refh[i]: raise ValueError(f"wrong frame for requested 0-based index {i}")
        if pts[j]!=refp[i]: raise ValueError(f"wrong PTS for requested 0-based index {i}")
def decoder_event_count(log):
    count=len(DECODER.findall(log))
    return count if count>0 else None
def parse_pts(log):
    tb=TIME_BASE.search(log)
    frames=list(SHOWINFO.finditer(log))
    if not frames: return []
    if tb is None: raise ValueError("showinfo time_base unavailable for emitted frames")
    base=(int(tb.group(1)),int(tb.group(2)))
    if base[0]<=0 or base[1]<=0: raise ValueError("invalid showinfo time_base")
    return [(int(m.group(2)),base) for m in frames]
def decode(path,seek=None,count=None):
    cmd=["ffmpeg","-hide_banner","-loglevel","info","-debug_ts","-copyts","-threads","1"]
    cmd += (["-ss",f"{seek/FPS:.9f}","-i",str(path)] if seek is not None else ["-i",str(path)])
    cmd += ["-an","-vf","showinfo","-fps_mode","passthrough"]
    if count is not None: cmd += ["-frames:v",str(count)]
    cmd += ["-f","rawvideo","-pix_fmt","yuv420p","pipe:1"]
    p=run(cmd); log=p.stderr.decode("utf-8","replace")
    return hashes(p.stdout),parse_pts(log),decoder_event_count(log)
def versions():
    return {x:run([x,"-version"]).stdout.decode().splitlines()[0] for x in ("ffmpeg","ffprobe")}
def benchmark(tmp):
    ver=versions(); src=tmp/"source.nut"
    run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i",
         f"testsrc2=size={W}x{H}:rate={FPS}","-frames:v",str(N),"-c:v","rawvideo","-pix_fmt","yuv420p",str(src)])
    paths={}
    for g in (1,60):
        p=tmp/f"gop{g}.mkv"
        run(["ffmpeg","-hide_banner","-loglevel","error","-i",str(src),"-frames:v",str(N),"-an",
             "-c:v","libx264","-preset","ultrafast","-qp","0","-pix_fmt","yuv420p",
             "-g",str(g),"-keyint_min",str(g),"-sc_threshold","0","-bf","0","-threads","1",str(p)])
        paths[str(g)]=p
    refs={}; out={}
    for g,p in paths.items():
        h,pts,ev=decode(p)
        if len(h)!=N or len(pts)!=N: raise ValueError(f"GOP {g}: full decode emitted {len(h)} frames/{len(pts)} PTS, expected {N}")
        refs[g]=(h,pts)
        out[g]={"file_bytes":p.stat().st_size,"reference_pass":{"requested_frames":N,"emitted_frames":len(h),
             "decoder_output_events":aggregate_events([ev]),"seek_count":0,"process_count":1}}
    if refs["1"]!=refs["60"]: raise ValueError("GOP encodes differ in full decoded frame hashes or PTS")
    for g,p in paths.items():
        rh,rp=refs[g]; methods={}
        for name,req in CASES.items():
            t=time.perf_counter(); ah,ap,ev=decode(p); elapsed=time.perf_counter()-t
            sh=[ah[i] for i in req]; sp=[ap[i] for i in req]; validate(req,sh,sp,rh,rp)
            methods[name+"_sequential"]={"requested_frame_indices_0_based":req,"requested_frames":len(req),
              "emitted_frames":len(ah),"requested_frames_found":len(sh),"decoder_output_events":aggregate_events([ev]),
              "seek_count":0,"process_count":1,"elapsed_seconds":elapsed}
            ph=[]; pp=[]; event_values=[]; t=time.perf_counter()
            for i in req:
                h,pts,e=decode(p,seek=i,count=1); ph+=h; pp+=pts; event_values.append(e)
            elapsed=time.perf_counter()-t; validate(req,ph,pp,rh,rp)
            methods[name+"_separate_seek"]={"requested_frame_indices_0_based":req,"requested_frames":len(req),
              "emitted_frames":len(ph),"requested_frames_found":len(ph),"decoder_output_events":aggregate_events(event_values),
              "seek_count":len(req),"process_count":len(req),"elapsed_seconds":elapsed}
            span=req[-1]-req[0]+1; t=time.perf_counter(); h,pts,e=decode(p,seek=req[0],count=span); elapsed=time.perf_counter()-t
            offsets=[i-req[0] for i in req]; gh=[h[i] for i in offsets]; gp=[pts[i] for i in offsets]
            validate(req,gh,gp,rh,rp)
            methods[name+"_grouped_seek"]={"requested_frame_indices_0_based":req,"requested_frames":len(req),
              "emitted_frames":len(h),"requested_frames_found":len(gh),"contiguous_frames_emitted_including_unrequested":len(h),
              "decoder_output_events":aggregate_events([e]),"seek_count":1,"process_count":1,"elapsed_seconds":elapsed}
        out[g]["methods"]=methods
    return {"schema":"ffmpeg-emitted-frame-benchmark-v1","status":"complete","versions":ver,
      "source":{"filter":f"testsrc2=size={W}x{H}:rate={FPS}","frames":N,"width":W,"height":H,"fps":FPS,
        "codec":"H.264/libx264","lossless":"-qp 0","b_frames":0,"encoder_threads":1,"decoder_threads":1,"gops":[1,60]},
      "frame_indexing":"0-based decoded presentation order",
      "pts_representation":"integer showinfo pts ticks plus exact rational showinfo time_base (num,den)",
      "cross_encode_full_decode_identical":True,"preview_build_cost":"not_measured",
      "decoder_output_event_definition":"Count FFmpeg -debug_ts log records matching 'decoder ->', including buffered decoder outputs visible at this logging boundary. Zero matches means null/not_observed, not zero. Counts vary by FFmpeg version/build.",
      "results":out}
def main():
    a=argparse.ArgumentParser(); a.add_argument("--output",type=Path,default=Path("ffmpeg_frame_benchmark.json")); args=a.parse_args()
    missing=[x for x in ("ffmpeg","ffprobe") if not shutil.which(x)]
    if missing:
        result={"schema":"ffmpeg-emitted-frame-benchmark-v1","status":"unavailable","reason":"missing executables: "+", ".join(missing)}
        args.output.write_text(json.dumps(result,indent=2)+"\n"); print(json.dumps(result,indent=2)); return 0
    try:
        with tempfile.TemporaryDirectory(prefix="ffmpeg-frame-bench-") as d: result=benchmark(Path(d))
        code=0
    except (subprocess.CalledProcessError,ValueError,OSError) as e:
        result={"schema":"ffmpeg-emitted-frame-benchmark-v1","status":"unavailable","reason":str(e),
                "versions":versions() if shutil.which("ffmpeg") and shutil.which("ffprobe") else {}}
        code=2
    args.output.write_text(json.dumps(result,indent=2)+"\n"); print(json.dumps(result,indent=2)); return code
if __name__=="__main__": sys.exit(main())
