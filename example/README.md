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
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### Warehouse sensor measurements and commands

On cr-server-002 (llvmpipe CPU), we counted messages received on all four topics together with `mujoco_ros_io v0.1.0-rc4`. Each fresh scene ran at a commanded 0.12 m/s with 3 s of warm-up followed by 10 s of sampling. The table shows the range across three runs and a separate fourth run. Load averages before and after the series were `22.61 21.14 17.15` → `31.00 23.60 18.32`. Color, depth and scan rates exceeded the earlier WSL measurements, but the host and sampling method also changed.

Use a separate Jazzy client for spot checks. The loop below samples one topic at a time. The client shares the simulator’s network namespace and uses the bundled profile with `SYSTEM_DEFAULT` for loopback UDP.

| Topic | Three runs (Hz) | Independent run (Hz) | Message |
| --- | ---: | ---: | --- |
| `/robot_camera_color/image_raw` | 54.9–56.9 | 54.3 | 640×480 `rgb8` |
| `/robot_camera_depth/image_raw` | 54.9–57.1 | 54.3 | 640×480 `32FC1` |
| `/robot_chassis/scan` | 55.0–57.1 | 54.2 | `len(ranges) = 3` |
| `/robot_imu/data` | 54.9–57.1 | 54.3 | `orientation_covariance[0] = -1` |

[CSV](../doc/verification/evidence/ros-rc4/receipts.csv) · [PNG](../doc/verification/evidence/ros-rc4/rates.png) · [H.264](../doc/verification/evidence/ros-rc4/warehouse-preview.mp4) · [RGB](../doc/verification/evidence/ros-rc4/warehouse.mp4)

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "warehouse:$profile" "$profile_dir/fastdds.xml"
for run in 1 2 3; do
docker run --rm \
  --network container:warehouse \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT ros:jazzy bash -ec '
for topic in /robot_camera_color/image_raw /robot_camera_depth/image_raw /robot_chassis/scan /robot_imu/data; do
  echo "$topic"
  type=sensor_msgs/msg/Image
  if [[ "$topic" == */scan ]]; then type=sensor_msgs/msg/LaserScan; fi
  if [[ "$topic" == */data ]]; then type=sensor_msgs/msg/Imu; fi
  timeout 12 ros2 topic echo --once "$topic" "$type" --no-daemon --no-arr > /tmp/msg
  head -20 /tmp/msg
  timeout -k 3 -s INT 10 env PYTHONUNBUFFERED=1 ros2 topic hz "$topic" || test "$?" = 124
done
'
done
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```

### `/cmd_vel`

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "warehouse:$profile" "$profile_dir/fastdds.xml"
docker run --rm \
  --network container:warehouse \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT ros:jazzy ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```
