import hashlib
import sys
import tempfile
import time
from pathlib import Path


def first_completions(samples):
    first = {}
    for done, digest in samples:
        first.setdefault(digest, done)
    return list(first.values())


def trailing_fps(samples, ends):
    times = first_completions(samples)
    return [sum(end - 1 < t <= end for t in times) for end in ends]


def gaps(times):
    return [b - a for a, b in zip(times, times[1:])]


def summarize(samples, elapsed):
    times = first_completions(samples)
    count = len(times)
    return count, count / elapsed, max(gaps(times), default=0)


def save_capture(output, frames, samples):
    output.mkdir(parents=True)
    with (output / "frames.rgb").open("wb") as stream:
        stream.writelines(frames)
    with (output / "frames.csv").open("w") as stream:
        stream.write("wall_done_s,rgb_sha256\n")
        for done, digest in samples:
            stream.write(f"{done:.9f},{digest}\n")


def capture(model, width, height, reduced, output=None):
    import mujoco
    from OpenGL import GL

    data = mujoco.MjData(model)
    for side in ("left", "right"):
        data.actuator(f"robot_{side}_wheel_drive").ctrl[0] = 3.0
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [1.55, 0, 0.37]
    camera.azimuth = 125
    camera.elevation = -24
    camera.distance = 4.1
    if reduced:
        model.vis.quality.offsamples = 0
        model.vis.quality.numslices = 12
        model.vis.quality.numstacks = 8

    with mujoco.Renderer(model, height, width) as renderer:
        if reduced:
            flags = mujoco.mjtRndFlag
            for flag in (flags.mjRND_SHADOW, flags.mjRND_REFLECTION, flags.mjRND_SKYBOX):
                renderer.scene.flags[flag] = 0
        print("renderer", GL.glGetString(GL.GL_RENDERER).decode(), flush=True)
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera=camera)
        for _ in range(20):
            renderer.render()

        samples = []
        frames = []
        step = 0
        dt = model.opt.timestep
        start = time.perf_counter()
        while time.perf_counter() - start < 10:
            deadline = len(samples) / 60
            time.sleep(max(0, start + deadline - time.perf_counter()))
            target = max(deadline, time.perf_counter() - start, (step + 1) * dt)
            if target >= 10:
                break
            while step * dt < target:
                mujoco.mj_step(model, data)
                step += 1
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, camera=camera)
            rgb = renderer.render().tobytes()
            done = time.perf_counter() - start
            samples.append((done, hashlib.sha256(rgb).hexdigest()))
            if output is not None:
                frames.append(rgb)
        time.sleep(max(0, start + 10 - time.perf_counter()))
        elapsed = time.perf_counter() - start

    if output is not None:
        save_capture(output, frames, samples)
    for done, digest in samples:
        print(f"{done:.9f},{digest}")
    distinct, fps, gap = summarize(samples, elapsed)
    print(f"frames {len(samples)} distinct {distinct} seconds {elapsed:.9f} fps {fps:.3f} gap_ms {gap * 1000:.3f}")


def main():
    import argparse

    import mujoco

    sys.path.insert(0, "/opt/mujoco/framework")
    from mj_devkit.scene import build_mjcf, load_scene

    parser = argparse.ArgumentParser()
    parser.add_argument("width", type=int, choices=(640, 320))
    parser.add_argument("settings", choices=("default", "reduced"))
    parser.add_argument("--output", type=Path, help="New directory for packed RGB24 and frame CSV")
    args = parser.parse_args()
    scene = Path("/opt/mujoco/example/warehouse_pushback.yaml")
    with tempfile.TemporaryDirectory() as directory:
        xml = build_mjcf(load_scene(scene), directory, [scene.parent])
        model = mujoco.MjModel.from_xml_path(str(xml))
        capture(model, args.width, args.width * 3 // 4, args.settings == "reduced", args.output)


if __name__ == "__main__":
    main()
