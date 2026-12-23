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
docker run --rm --ipc shareable --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc3@sha256:b9727111183f4575fea6978397a493c26979695d0686be29efe3d31125422d4e \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 仓库传感器实测结果和命令

rc3 镜像不含 ROS CLI。行驶前，请在另一个终端运行以下 Jazzy 客户端。以下频率使用 `mujoco_ros_io v0.1.0-rc2` 测得，仅反映一台 WSL2 主机（NVIDIA GeForce RTX 5070 Ti，D3D12 渲染器）在测量时不同负载下的表现，并非预期频率。表中分别列出每个话题测量 3 次（每次 10 秒）所得的最终平均频率范围和独立测量的范围。

| Topic | 3 次测量 (Hz) | 独立测量 (Hz) | `ros2 topic echo --once` |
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
