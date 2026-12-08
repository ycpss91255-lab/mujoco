from pathlib import Path

import mujoco


def test_pendulum_demo_camera_frames_the_sweep():
    entry = Path("example/models/pendulum/pendulum.xml")
    model = mujoco.MjModel.from_xml_path(str(entry))
    data = mujoco.MjData(model)
    with mujoco.Renderer(model, height=480, width=640) as renderer:
        for angle in (-.8, 0, 1.65):
            data.qpos[0] = angle
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, camera="demo")
            pixels = renderer.render()
            red, green, blue = pixels.transpose(2, 0, 1).astype(float)
            bob = (red > 100) & (red > 1.4 * green) & (green > 1.25 * blue)
            ys, xs = bob.nonzero()
            assert len(xs) > 1400
            assert xs.min() > 10 and xs.max() < 629
            assert ys.min() > 10 and ys.max() < 469
