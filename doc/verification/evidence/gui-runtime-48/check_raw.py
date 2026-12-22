from pathlib import Path
import sys


def test_raw_capture(directory):
    source = (directory / "source.sha256").read_text().splitlines()
    frames = [line for line in source if not line.startswith("#")]
    assert len(frames) == 600, f"expected 600 frames, got {len(frames)}"
    assert "nb_read_frames=600" in (directory / "ffprobe.txt").read_text().splitlines()
    assert "#tb 0: 1/1000000" in source
    timestamps = [int(line.split(",")[2]) for line in frames]
    assert all(a < b for a, b in zip(timestamps, timestamps[1:]))
    distinct = len({line.split(",")[-1] for line in frames})
    changed = (directory / "decimated.sha256").read_text().splitlines()
    retained = sum(not line.startswith("#") for line in changed)
    rate = 1_000_000 * (len(frames) - 1) / (timestamps[-1] - timestamps[0])
    motion = (directory / "motion.txt").read_text().splitlines()
    assert f"Measured source sampling: {rate:.2f} fps" in motion
    assert f"Measured distinct source frames: {rate * distinct / len(frames):.2f} fps" in motion
    assert f"Measured decimated source frames: {rate * retained / len(frames):.2f} fps" in motion


if __name__ == "__main__":
    test_raw_capture(Path(sys.argv[1]))
