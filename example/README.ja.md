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

床のパレットを押すには、[mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) レイヤーで `MJ_IO_PLUGIN=mujoco_ros_io:setup` を指定して倉庫シーンを起動し、別の端末から `/cmd_vel` に前進速度を送ります。 rc1 は走行と関節状態の取得に対応しています。カメラ画像には rc2 で予定されているセンサー対応が必要です。

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc1@sha256:1ada1e56192ba76b30981cc5cef2a8ae53f1c13627960ce9a1e5db3cd8de2d78 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

```bash
docker exec warehouse /usr/local/lib/base/entrypoint.sh ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
