# MuJoCo

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

<a id="camera-bot"></a>
## 相機機器人

使用標準驅動程式與 Jazzy IO 外掛執行場景 YAML。兩個標記提供前向相機固定的參照。

`MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml`

[ROS 2 Jazzy](ros2/README.zh-TW.md)

<a id="pendulum"></a>
## 擺錘

擺錘展示鉸鏈運動與網格資源。

`just run scene example/models/pendulum/pendulum.xml`

<a id="warehouse-pushback"></a>
## 後推式倉儲場景

這個基本幾何場景包含移動底座、後推式貨架和三個藍色棧板。機器人模型配有前向相機、三射線光達、加速度計及陀螺儀。

若要推動地上的棧板，請在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 映像層設定 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 並啟動倉庫場景，再從另一個終端透過 `/cmd_vel` 傳送前進速度。 rc1 支援行駛與關節回饋。相機影像需等到預計支援感測器的 rc2。

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc1@sha256:1ada1e56192ba76b30981cc5cef2a8ae53f1c13627960ce9a1e5db3cd8de2d78 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

```bash
docker exec warehouse /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
