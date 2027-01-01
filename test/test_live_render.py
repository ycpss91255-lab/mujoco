import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from live_render import first_completions, gaps, save_capture, summarize, trailing_fps


class LiveRenderTest(unittest.TestCase):
    def test_distinct_fps_and_longest_gap(self):
        samples = [(0.25, "a"), (0.5, "a"), (1.25, "b"), (1.5, "c")]
        self.assertEqual(summarize(iter(samples), 2.0), (3, 1.5, 1.0))

    def test_capture_files_preserve_frame_order_and_duplicates(self):
        frames = [b"abc", b"xyz", b"abc"]
        samples = [(i / 4, hashlib.sha256(rgb).hexdigest()) for i, rgb in enumerate(frames)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            save_capture(output, frames, samples)
            self.assertTrue((output / "frames.rgb").is_file())
            self.assertEqual((output / "frames.rgb").read_bytes(), b"abcxyzabc")
            with (output / "frames.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([(float(r["wall_done_s"]), r["rgb_sha256"]) for r in rows], samples)

    def test_trailing_second_excludes_left_boundary_and_repeated_frames(self):
        samples = [(0.25, "a"), (0.75, "b"), (1.0, "a"), (1.25, "c")]
        self.assertEqual(trailing_fps(samples, [1, 1.25, 2]), [2, 2, 1])

    def test_gaps_between_first_appearances(self):
        samples = [(0.25, "a"), (0.75, "b"), (1.0, "a"), (1.5, "c")]
        self.assertEqual(gaps(first_completions(samples)), [0.5, 0.75])
        self.assertEqual(gaps([]), [])
