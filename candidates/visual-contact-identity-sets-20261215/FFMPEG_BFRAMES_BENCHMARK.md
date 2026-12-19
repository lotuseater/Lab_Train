# FFmpeg B-frame and GOP-boundary control

Standalone extension to the offline benchmark in #125. Run from this directory:

```sh
python3 -m unittest -v test_benchmark_ffmpeg_bframes.py
python3 benchmark_ffmpeg_bframes.py --output ffmpeg_bframes_benchmark.json
```

Requires Python 3, FFmpeg/ffprobe, and libx264. Generates only a 180-frame civilian synthetic `testsrc2` clip. The existing #125 zero-B controls and their source files are unchanged.

The additional profile is deliberately lossy H.264 (CRF 18), GOP 60, requested `-bf 3`. The CLI refuses to report a completed B-frame profile unless ffprobe actually observes B pictures and keyframes at decoded presentation indices 0, 60, and 120. Targets 59/60/61 and 119/120/121 test before/on/after both GOP boundaries.

No hashes are compared across encodes or against the lossless profile. The exact encoded B-frame file is fully decoded first; each seek is requested using that reference frame's exact integer PTS and rational time base, then checked against the same-file full-decode SHA-256 and PTS. A shifted frame or mismatched timestamp fails the run. The report separates requested, emitted, found, decoder-output events, and elapsed time. Event counts are FFmpeg logging diagnostics, not codec-operation counts. The single run is not a speedup claim; preview construction remains not measured.

Negative tests cover a profile with no B pictures and frame/PTS shifts. This is an offline decoder/seek correctness control only, not model or tracker evaluation.