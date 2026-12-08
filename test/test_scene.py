from pathlib import Path

import pytest

from mj_devkit.scene import build_mjcf, load_scene, to_spawn_specs


def test_spawn_specs(tmp_path):
    (tmp_path / "pkg").mkdir()
    model = tmp_path / "pkg/block.xml"
    model.touch()
    pose = {"xyz": [1, 2, 3], "rpy": [0, 0, 90]}
    scene = {"robot": {"model": "package://pkg/block.xml", "pose": pose},
             "objects": [{"model": "pkg/block.xml", "pose": pose, "count": 2,
                          "spacing": [2, 0, 0], "mobility": "dynamic"}]}
    robot, first, second = to_spawn_specs(scene, [tmp_path])
    assert (robot.name, robot.model, robot.xyz) == ("robot", model, (1, 2, 3))
    assert first.quat == pytest.approx((2**-.5, 0, 0, 2**-.5))
    assert second.xyz == (3, 2, 3)
    assert second.mobility == "dynamic"
    scene["robot"]["sensors"] = {}
    with pytest.raises(ValueError, match="sensors"):
        to_spawn_specs(scene, [tmp_path])
    with pytest.raises(FileNotFoundError, match=str(tmp_path)):
        to_spawn_specs({"robot": {"model": "missing.xml"}}, [tmp_path])


def test_staged_assets(tmp_path):
    from mjviz import Config, Simulation

    pendulum = Path("example/models/pendulum/pendulum.xml").resolve()
    block = tmp_path / "block.xml"
    block.write_text('<mujoco><worldbody><body name="block"><geom size=".1"/></body></worldbody></mujoco>')
    source = tmp_path / "scene.yaml"
    source.write_text(f"""
robot: {{model: {pendulum}}}
objects:
  - model: {block}
    pose: {{xyz: [1, 0, 1], rpy: [0, 0, 0]}}
    count: 2
    spacing: [1, 0, 0]
    mobility: dynamic
environment: {{ground_plane: false, light: false}}
""")
    stage = tmp_path / "stage"
    entry = build_mjcf(load_scene(source), stage)
    sim = Simulation(Config(entry, 9010, 60, "", False))
    assert sim.model.nbody == 6
    assert sim.model.nq == 15
    assert sim.manifest["files"] == ["assets/robot/meshes/bob.obj", "scene.xml"]
