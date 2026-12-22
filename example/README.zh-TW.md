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
docker run --rm --label owner=mujoco-90 --ipc shareable --name warehouse -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc2@sha256:76a7d4aa9e52f4a9d40dc0d3354401660bb25cba60a200e0a2371a12dc02224b \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
```

<a id="warehouse-sensors"></a>
### 倉庫感測器實測結果與指令

rc2 映像檔未包含 ROS CLI。行駛前，請在另一個終端執行以下 Jazzy 用戶端。各頻率為在 WSL2 上量測 10 秒期間最後一次回報的平均值，會隨負載變化。

| Topic | Hz | `ros2 topic echo --once` |
| --- | ---: | --- |
| `/camera_bot/camera/color/image_raw` | 21.350 | 640×480 `rgb8` |
| `/camera_bot/camera/depth/image_raw` | 15.745 | 640×480 `32FC1` |
| `/robot_chassis/scan` | 35.569 | `len(ranges) = 3` |

```bash
docker run --rm --label owner=mujoco-90 \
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
```

### `/cmd_vel`

```bash
docker run --rm --label owner=mujoco-90 \
  --network container:warehouse --ipc container:warehouse \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=73 \
  -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros:jazzy ros2 topic pub --rate 20 \
  /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'
```
