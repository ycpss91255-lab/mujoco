"""Render a ten-second pendulum simulation using MuJoCo's offscreen renderer."""

import argparse
import os
from pathlib import Path
import subprocess


import numpy as np


def require_visible_motion(first, last):
    changed = np.any(np.abs(first.astype(np.int16) - last) > 15, axis=-1)
    if np.mean(changed) < .003:
        raise ValueError("the rendered frames show no visible motion")


def record(output, ffmpeg):
    os.environ.setdefault("MUJOCO_GL", "egl")
    import mujoco

    entry = Path(__file__).resolve().parents[2] / "example/models/pendulum/pendulum.xml"
    model = mujoco.MjModel.from_xml_path(str(entry))
    data = mujoco.MjData(model)
    width, height, fps = 640, 480, 30
    with mujoco.Renderer(model, height, width) as renderer, subprocess.Popen([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pixel_format", "rgb24", "-video_size", f"{width}x{height}", "-framerate", str(fps),
        "-i", "-", "-an", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(output),
    ], stdin=subprocess.PIPE) as encoder:
        for frame in range(10 * fps):
            while data.time < frame / fps:
                mujoco.mj_step(model, data)
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, camera="demo")
            pixels = renderer.render()
            if frame == 0:
                first = pixels.copy()
            if frame == fps // 2:
                require_visible_motion(first, pixels)
            encoder.stdin.write(pixels.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed to encode the demo")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    record(args.output, args.ffmpeg)
