import json
import unittest
from pathlib import Path
from benchmark_ffmpeg_frames import aggregate_events, decoder_event_count, parse_pts, validate
class EmittedFrameTests(unittest.TestCase):
    def setUp(self): self.h=["a","b","c"]; self.p=[(0,(1,30)),(1,(1,30)),(2,(1,30))]
    def test_exact_frames(self): validate([1,2],["b","c"],[(1,(1,30)),(2,(1,30))],self.h,self.p)
    def test_wrong_frame(self):
        with self.assertRaisesRegex(ValueError,"wrong frame"): validate([1],["a"],[(1,(1,30))],self.h,self.p)
    def test_missing_frame(self):
        with self.assertRaisesRegex(ValueError,"requested 2 frames, emitted 1"): validate([1,2],["b"],[(1,(1,30))],self.h,self.p)
    def test_wrong_pts(self):
        with self.assertRaisesRegex(ValueError,"wrong PTS"): validate([1],["b"],[(99,(1,30))],self.h,self.p)
    def test_out_of_range(self):
        with self.assertRaisesRegex(ValueError,"out of range"): validate([9],["x"],[(9,(1,30))],self.h,self.p)
    def test_missing_decoder_marker_is_not_observed(self):
        self.assertIsNone(decoder_event_count("frame decoded; marker absent"))
        self.assertEqual(aggregate_events([None]),{"value":None,"status":"not_observed"})
        # A missing diagnostic marker must not invalidate independent identity.
        validate([0],["a"],[(0,(1,30))],["a"],[(0,(1,30))])
    def test_partial_aggregate_is_not_zero_or_partial_sum(self):
        self.assertEqual(aggregate_events([7,None]),{"value":None,"status":"not_observed"})
        self.assertEqual(aggregate_events([7,3]),{"value":10,"status":"observed"})
    def test_exact_pts_ticks_not_rounded_time(self):
        log=("[Parsed_showinfo_0] config in time_base: 1/30000, frame_rate: 30000/1001\n"
             "[Parsed_showinfo_0] n: 0 pts: 1000 pts_time:0.033\n"
             "[Parsed_showinfo_0] n: 1 pts: 1001 pts_time:0.033\n")
        pts=parse_pts(log)
        self.assertEqual(pts,[(1000,(1,30000)),(1001,(1,30000))])
        self.assertNotEqual(pts[0],pts[1])
    def test_committed_summary_declares_projection(self):
        summary=json.loads(Path(__file__).with_name("observed-summary.json").read_text())
        self.assertEqual(summary["schema"],"ffmpeg-emitted-frame-benchmark-summary-v1")
        self.assertEqual(summary["projection_of_schema"],"ffmpeg-emitted-frame-benchmark-v1")
        self.assertEqual(set(summary["omitted_fields"]),{
            "results.*.file_bytes",
            "results.*.reference_pass.seek_count",
            "results.*.reference_pass.process_count",
            "results.*.methods.*.seek_count",
            "results.*.methods.*.process_count",
            "results.*.methods.*.elapsed_seconds",
        })
if __name__=="__main__": unittest.main()
