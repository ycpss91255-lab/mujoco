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

若要透過 ROS 傳送前進速度，請在啟動 `stream-ros-legacy` 前在 `.env.local` 中設定 `MJ_IO_PLUGIN=mjviz.ros:setup_ros`。請在另一個終端機執行最後一個指令。

```bash
just docker build -t stream-ros-legacy
just docker run -t stream-ros-legacy -d
MJ_SCENE_STAGE=stream-ros-legacy just run scene example/warehouse_pushback.yaml
just docker exec -t stream-ros-legacy /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
