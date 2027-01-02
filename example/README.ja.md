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
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 倉庫のセンサー実測値とコマンド

cr-server-002（CPU、llvmpipe）で `mujoco_ros_io v0.1.0-rc4` を使い、4 トピックの受信数を同時に測定しました。毎回シーンを起動し直し、速度指令 0.12 m/s で 3 秒間の準備後に 10 秒間測定しました。表は 3 回の範囲と独立した 4 回目の結果です。一連の測定前後の平均負荷は `22.61 21.14 17.15` → `31.00 23.60 18.32` でした。カラー、深度、スキャンの受信頻度は以前の WSL での測定より高く、ホストと測定方法も異なります。

次の Jazzy クライアントは個別の確認用に各トピックを順に測定します。シミュレーターとネットワーク名前空間を共有し、付属のプロファイルと `SYSTEM_DEFAULT` でループバック UDP を使います。

| Topic | 3 回の測定 (Hz) | 独立した測定 (Hz) | メッセージ |
| --- | ---: | ---: | --- |
| `/robot_camera_color/image_raw` | 54.9–56.9 | 54.3 | 640×480 `rgb8` |
| `/robot_camera_depth/image_raw` | 54.9–57.1 | 54.3 | 640×480 `32FC1` |
| `/robot_chassis/scan` | 55.0–57.1 | 54.2 | `len(ranges) = 3` |
| `/robot_imu/data` | 54.9–57.1 | 54.3 | `orientation_covariance[0] = -1` |

[CSV](../doc/verification/evidence/ros-rc4/receipts.csv) · [PNG](../doc/verification/evidence/ros-rc4/rates.png) · [H.264](../doc/verification/evidence/ros-rc4/warehouse-preview.mp4) · [RGB](../doc/verification/evidence/ros-rc4/warehouse.mp4)

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "warehouse:$profile" "$profile_dir/fastdds.xml"
for run in 1 2 3; do
docker run --rm \
  --network container:warehouse \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT ros:jazzy bash -ec '
for topic in /robot_camera_color/image_raw /robot_camera_depth/image_raw /robot_chassis/scan /robot_imu/data; do
  echo "$topic"
  type=sensor_msgs/msg/Image
  if [[ "$topic" == */scan ]]; then type=sensor_msgs/msg/LaserScan; fi
  if [[ "$topic" == */data ]]; then type=sensor_msgs/msg/Imu; fi
  timeout 12 ros2 topic echo --once "$topic" "$type" --no-daemon --no-arr > /tmp/msg
  head -20 /tmp/msg
  timeout -k 3 -s INT 10 env PYTHONUNBUFFERED=1 ros2 topic hz "$topic" || test "$?" = 124
done
'
done
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```

### `/cmd_vel`

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "warehouse:$profile" "$profile_dir/fastdds.xml"
docker run --rm \
  --network container:warehouse \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT ros:jazzy ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```
