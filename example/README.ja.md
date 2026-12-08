# MuJoCo

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

<a id="camera-bot"></a>
## カメラロボット

標準ドライバーと Jazzy IO プラグインでシーン YAML を実行します。二つの目印が前方カメラの基準になります。

`MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml`

[ROS 2 Jazzy](ros2/README.ja.md)

<a id="pendulum"></a>
## 振り子

振り子はヒンジの運動とメッシュアセットを示します。

`just run scene example/models/pendulum/pendulum.xml`

<a id="warehouse-pushback"></a>
## プッシュバック式の倉庫シーン

基本形状で構成した移動台車、プッシュバック式ラック、青いパレット三枚を配置します。ロボットには前方カメラ、三方向の LiDAR、加速度計、ジャイロを搭載しています。

ROS から前進速度を送るには、`stream-ros-legacy` の起動前に `.env.local` で `MJ_IO_PLUGIN=mjviz.ros:setup_ros` を設定します。最後のコマンドは別の端末で実行します。

```bash
just docker build -t stream-ros-legacy
just docker run -t stream-ros-legacy -d
MJ_SCENE_STAGE=stream-ros-legacy just run scene example/warehouse_pushback.yaml
just docker exec -t stream-ros-legacy /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
