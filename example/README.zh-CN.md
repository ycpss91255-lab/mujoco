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
docker run --rm --label owner=mujoco-90 --ipc shareable --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc2@sha256:76a7d4aa9e52f4a9d40dc0d3354401660bb25cba60a200e0a2371a12dc02224b \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 仓库传感器实测结果和命令

rc2 镜像不含 ROS CLI。行驶前，请在另一个终端运行以下 Jazzy 客户端。各频率为在 WSL2 上测量 10 秒期间最后一次报告的平均值，会随负载变化。

| Topic | Hz | `ros2 topic echo --once` |
| --- | ---: | --- |
| `/camera_bot/camera/color/image_raw` | 21.350 | 640×480 `rgb8` |
| `/camera_bot/camera/depth/image_raw` | 15.745 | 640×480 `32FC1` |
| `/robot_chassis/scan` | 35.569 | `len(ranges) = 3` |

```bash
docker run --rm --label owner=mujoco-90 \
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
```

### `/cmd_vel`

```bash
docker run --rm --label owner=mujoco-90 \
  --network container:warehouse --ipc container:warehouse \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros:jazzy ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
