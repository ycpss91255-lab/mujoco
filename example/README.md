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

To push the floor pallet, run the warehouse scene in the [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) layer with `MJ_IO_PLUGIN=mujoco_ros_io:setup`. Send forward velocity on `/cmd_vel` from a second terminal.

```bash
docker run --rm --ipc shareable --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc3@sha256:b9727111183f4575fea6978397a493c26979695d0686be29efe3d31125422d4e \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### Warehouse sensor measurements and commands

The rc3 image has no ROS CLI. Run this Jazzy client in another terminal before driving. The rates below were measured with `mujoco_ros_io v0.1.0-rc2` and reflect the varying load on one WSL2 host with an NVIDIA GeForce RTX 5070 Ti (D3D12 renderer). These observations are not expected rates. The first rate column gives the range of final averages from three 10 s runs per topic. The second rate column gives the range from independent runs.

| Topic | Three runs (Hz) | Independent runs (Hz) | `ros2 topic echo --once` |
| --- | ---: | ---: | --- |
| `/camera_bot/camera/color/image_raw` | 21.596–28.713 | 17.3–18.8 | 640×480 `rgb8` |
| `/camera_bot/camera/depth/image_raw` | 22.023–25.694 | 19.8–22.5 | 640×480 `32FC1` |
| `/robot_chassis/scan` | 29.093–34.642 | 33.4–37.2 | `len(ranges) = 3` |

```bash
for run in 1 2 3; do
docker run --rm \
  --network container:warehouse --ipc container:warehouse \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros:jazzy bash -ec '
for topic in /camera_bot/camera/color/image_raw /camera_bot/camera/depth/image_raw /robot_chassis/scan; do
  echo "$topic"
  type=sensor_msgs/msg/Image
  if [[ "$topic" == */scan ]]; then type=sensor_msgs/msg/LaserScan; fi
  timeout 12 ros2 topic echo --once "$topic" "$type" --no-daemon --no-arr > /tmp/msg
  head -20 /tmp/msg
  timeout -k 3 -s INT 10 env PYTHONUNBUFFERED=1 ros2 topic hz "$topic" || test "$?" = 124
done
'
done
```

### `/cmd_vel`

```bash
docker run --rm \
  --network container:warehouse --ipc container:warehouse \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros:jazzy ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
