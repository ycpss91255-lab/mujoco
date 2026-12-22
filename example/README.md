# MuJoCo

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

<a id="camera-bot"></a>
## Camera bot

Use the camera bot Scene YAML with the standard driver and the Jazzy IO plugin. The two markers give the forward-facing camera fixed reference points.

`MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml`

[ROS 2 Jazzy](ros2/README.md)

<a id="pendulum"></a>
## Pendulum

The pendulum demonstrates a moving hinge and a mesh asset.

`just run scene example/models/pendulum/pendulum.xml`

<a id="warehouse-pushback"></a>
## Warehouse push-back

The primitive warehouse scene stages a mobile base, a push-back fixture with three blue pallets, and a fourth pallet on the floor in front of the base. The robot model includes a forward camera, a three-ray lidar, and an accelerometer and gyro.

To push the floor pallet, run the warehouse scene in the [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) layer with `MJ_IO_PLUGIN=mujoco_ros_io:setup`. Send forward velocity on `/cmd_vel` from a second terminal. The rc1 layer supports driving and joint feedback. Camera images require a sensor-enabled layer planned for rc2.

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc1@sha256:1ada1e56192ba76b30981cc5cef2a8ae53f1c13627960ce9a1e5db3cd8de2d78 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

```bash
docker exec warehouse /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
