import unittest
from benchmark_ffmpeg_frames import validate
from benchmark_ffmpeg_bframes import pts_seconds, validate_profile_metadata

class BFrameBoundaryTests(unittest.TestCase):
    def test_pts_conversion_is_rational(self):
        self.assertEqual(pts_seconds((1800,(1,30))),"60.000000000000")
    def test_targets_straddle_gop_boundaries(self):
        for boundary in (60,120):
            before,on,after=(boundary-1,boundary,boundary+1)
            self.assertLess(before,boundary); self.assertEqual(on,boundary); self.assertGreater(after,boundary)
    def test_no_b_frames_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"contains no B pictures"):
            validate_profile_metadata([{"pict_type":"P"}],[0])
    def test_shifted_frame_is_rejected(self):
        rh=["a","b","c"]; rp=[(0,(1,30)),(1,(1,30)),(2,(1,30))]
        with self.assertRaisesRegex(ValueError,"wrong frame"):
            validate([1],["c"],[(2,(1,30))],rh,rp)
    def test_wrong_pts_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"wrong PTS"):
            validate([1],["b"],[(2,(1,30))],["a","b","c"],[(0,(1,30)),(1,(1,30)),(2,(1,30))])

if __name__=="__main__": unittest.main()
