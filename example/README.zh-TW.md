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

`MJ_SCENE_STAGE=stream just run scene example/warehouse_pushback.yaml`
