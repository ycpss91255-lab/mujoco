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

床のパレットを押すには、[mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) レイヤーで `MJ_IO_PLUGIN=mujoco_ros_io:setup` を指定して倉庫シーンを起動し、別の端末から `/cmd_vel` に前進速度を送ります。

```bash
docker run --rm --ipc shareable --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc3@sha256:b9727111183f4575fea6978397a493c26979695d0686be29efe3d31125422d4e \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 倉庫のセンサー実測値とコマンド

rc3 イメージには ROS CLI がないため、走行前に別の端末で次の Jazzy クライアントを実行します。以下は `mujoco_ros_io v0.1.0-rc2` を使用して WSL2 ホスト 1 台（NVIDIA GeForce RTX 5070 Ti、D3D12 レンダラー）で測定時の負荷に応じて変動した実測値で、期待値ではありません。各トピックを 10 秒ずつ 3 回測定したときの最終平均値の範囲と、別途測定した範囲を示します。

| Topic | 3 回の測定 (Hz) | 独立した測定 (Hz) | `ros2 topic echo --once` |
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
