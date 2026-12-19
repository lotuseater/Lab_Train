import unittest
from benchmark_ffmpeg_frames import validate

class EmittedFrameTests(unittest.TestCase):
    def setUp(self): self.h=["a","b","c"]; self.p=[0.0,1/30,2/30]
    def test_exact_frames(self): validate([1,2],["b","c"],[1/30,2/30],self.h,self.p)
    def test_wrong_frame(self):
        with self.assertRaisesRegex(ValueError,"wrong frame"): validate([1],["a"],[1/30],self.h,self.p)
    def test_missing_frame(self):
        with self.assertRaisesRegex(ValueError,"requested 2 frames, emitted 1"): validate([1,2],["b"],[1/30],self.h,self.p)
    def test_wrong_pts(self):
        with self.assertRaisesRegex(ValueError,"wrong PTS"): validate([1],["b"],[99.0],self.h,self.p)
    def test_out_of_range(self):
        with self.assertRaisesRegex(ValueError,"out of range"): validate([9],["x"],[9.0],self.h,self.p)
if __name__=="__main__": unittest.main()
