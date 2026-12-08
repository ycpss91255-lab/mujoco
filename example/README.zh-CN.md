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

`MJ_SCENE_STAGE=stream just run scene example/warehouse_pushback.yaml`
