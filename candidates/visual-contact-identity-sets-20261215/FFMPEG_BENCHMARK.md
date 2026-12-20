# FFmpeg emitted-frame benchmark

An offline systems benchmark, separate from the synthetic identity-set training data and prior synthetic read-count controls. No model, GPU, remote runner, real footage, or committed media binaries.

## Run

Requires Python 3 and FFmpeg/ffprobe; FFmpeg must include libx264.

```sh
python3 -m unittest -v
python3 benchmark_ffmpeg_frames.py --output ffmpeg_frame_benchmark.json
```

The script creates a temporary 180-frame `testsrc2` source at 320x240/30 fps and lossless H.264 encodes (`-qp 0`) with GOP 1 and GOP 60, no B-frames, and one encoder thread. Temporary media is deleted after the run. Exact commands are constructed in the script. Missing FFmpeg/ffprobe or unavailable libx264 yields an explicit `status: unavailable` record; missing executables exit successfully, failed operations exit nonzero.

## Measurement contract

Indices are zero-based decoded presentation order. Both complete 180-frame decodes must match at every frame SHA-256 and PTS. Each requested frame is then checked against that full-decode reference by hash and PTS.

For both near (73,74) and far (73,149) requests, compare sequential full decode, one separate accurate seek/process per requested frame, and one grouped seek to the first index emitting the contiguous span through the last index. Intermediate frames count as emitted even when unrequested.

JSON separates `requested_frames`, `emitted_frames`, and `requested_frames_found`, plus decoder-output events, seeks, processes, and elapsed wall time. `decoder_output_events` counts FFmpeg `-debug_ts` records matching `decoder ->`, including buffered outputs at that logging boundary. It is not an internal codec-operation or bytes-read count; exact counts vary by FFmpeg version/build and are not portable constants. Preview-build cost is `not_measured` because the benchmark starts from an already encoded clip.

`observed-summary.json` is a compact historical projection, not the complete CLI output. Its distinct `ffmpeg-emitted-frame-benchmark-summary-v1` schema names the full source schema and explicitly lists omitted file-size, process/seek-count, and single-run timing fields. Consumers must not treat absent projected fields as zero or unavailable measurements.

Grouped seek is accepted only if every requested frame's hash and PTS match the full-decode reference. Distant requests may cause many unrequested intermediate frames to be emitted, so grouping is not automatically cheaper.

## Tests and limits

Dependency-free tests cover exact, wrong, missing, out-of-range, and wrong-PTS frame results. End-to-end checks cover complete cross-encode parity and requested-frame hash/PTS equality. This synthetic clip is only a decoder/seek accounting control; it makes no claim about model quality, tracking accuracy, real video, other codecs, or every FFmpeg build.

## Exact timestamp and event-count semantics (revision)

Decoder threads are pinned with input option `-threads 1` before `-i`, separately from encoder `-threads 1`. Frame timestamps are compared as `(integer_pts_ticks, (time_base_num, time_base_den))` from `showinfo`; rounded `pts_time` is not used for equality. A missing `decoder ->` marker is represented as `null` with status `not_observed`. Aggregated decoder events are also null/not_observed if any contributing process is unobserved; a partial sum is never presented as a complete total. This does not invalidate independently successful frame hash/PTS identity checks.
