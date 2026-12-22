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

要推动地上的托盘，请在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 镜像层设置 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 并启动仓库场景，再从另一个终端通过 `/cmd_vel` 发送前进速度。 rc1 支持行驶和关节反馈。相机图像需要等待计划支持传感器的 rc2。

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc1@sha256:1ada1e56192ba76b30981cc5cef2a8ae53f1c13627960ce9a1e5db3cd8de2d78 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

```bash
docker exec warehouse /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
