# MuJoCo

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

<a id="camera-bot"></a>
## 相机机器人

使用标准驱动程序和 Jazzy IO 插件运行场景 YAML。两个标记为前向相机提供固定参考。

`MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml`

[ROS 2 Jazzy](ros2/README.zh-CN.md)

<a id="pendulum"></a>
## 摆锤

摆锤展示铰链运动与网格资源。

`just run scene example/models/pendulum/pendulum.xml`

<a id="warehouse-pushback"></a>
## 后推式仓储场景

此基础几何场景包含移动底座、后推式货架和三个蓝色托盘。机器人模型配有前向相机、三射线激光雷达、加速度计和陀螺仪。

要推动地上的托盘，请在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 镜像层设置 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 并启动仓库场景，再从另一个终端通过 `/cmd_vel` 发送前进速度。

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 仓库传感器实测结果和命令

在 cr-server-002（CPU，llvmpipe）上使用 `mujoco_ros_io v0.1.0-rc4` 同时统计四个话题的接收量。每次重新启动场景，发送 0.12 m/s 的速度指令，预热 3 秒后采样 10 秒。下表列出三次测量的范围和第四次独立测量的结果。整组测量前后的平均负载为 `22.61 21.14 17.15` → `31.00 23.60 18.32`。彩色、深度和扫描的接收频率高于之前的 WSL 结果，主机和测量方法也有变化。

以下 Jazzy 客户端逐个检查话题。它与模拟器共享网络命名空间，使用随镜像提供的配置文件和 `SYSTEM_DEFAULT` 通过回环 UDP 通信。

| Topic | 3 次测量 (Hz) | 独立测量 (Hz) | 消息 |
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
