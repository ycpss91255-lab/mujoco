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

若要推動地上的棧板，請在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 映像層設定 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 並啟動倉庫場景，再從另一個終端透過 `/cmd_vel` 傳送前進速度。

```bash
docker run --rm --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46 \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 倉庫感測器實測結果與指令

在 cr-server-002（CPU，llvmpipe）上使用 `mujoco_ros_io v0.1.0-rc4` 同時統計四個主題的接收量。每次重新啟動場景，發送 0.12 m/s 的速度指令，暖機 3 秒後取樣 10 秒。下表列出三次量測的範圍和第四次獨立量測的結果。整組量測前後的平均負載為 `22.61 21.14 17.15` → `31.00 23.60 18.32`。彩色、深度和掃描的接收頻率高於先前的 WSL 結果，主機和量測方法也有變化。

以下 Jazzy 用戶端逐一檢查主題。它與模擬器共用網路命名空間，使用映像檔內附的設定檔和 `SYSTEM_DEFAULT` 透過回送 UDP 通訊。

| Topic | 3 次量測 (Hz) | 獨立量測 (Hz) | 訊息 |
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
