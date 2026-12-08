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

Set `MJ_IO_PLUGIN=mjviz.ros:setup_ros` in `.env.local` before starting `stream-ros-legacy`. Run the scene and publish a forward velocity from a second terminal to push the floor pallet. The wheel controller stops after 0.5 s of simulated time without a command.

```bash
just docker build -t stream-ros-legacy
just docker run -t stream-ros-legacy -d
MJ_SCENE_STAGE=stream-ros-legacy just run scene example/warehouse_pushback.yaml
just docker exec -t stream-ros-legacy /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
