# example/ros2 -- 應用端 ROS 2 範本

這些 ROS 2 Jazzy 節點訂閱 MuJoCo 場景的相機影像，並透過 `/cmd_vel` 發布速度指令。

這就是「ROS 2 預設雙向拓樸」在結構上的體現：框架負責
MuJoCo 端的橋接 wiring；你的應用邏輯寫在這邊的標準 ROS 2 套件裡。

提供兩種範本讓你挑語言：

| 套件 | Build type | 語言 | 節點 |
|---|---|---|---|
| [`src/example_app_py`](src/example_app_py/) | `ament_python` | Python | `camera_subscriber`、`cmd_vel_publisher` |
| [`src/example_app_cpp`](src/example_app_cpp/) | `ament_cmake` | C++ | `camera_subscriber`、`cmd_vel_publisher` |

兩種範本都「精簡但真實」：可被 colcon 建置、`ament_lint` 乾淨。複製一份、
改名、把節點內容換成你自己的邏輯即可。

<a id="topics"></a>
## Topic

下表列出節點的預設值。若場景使用其他相機命名空間，請將 `camera_topic` 設為對應的影像 topic，例如 Jetbot 整合測試場景的 `/jetbot/camera_color/image_raw`。

| 方向 | Topic | 型別 | ROS 2 參數 |
|---|---|---|---|
| MuJoCo -> 應用（inbound） | `/robot_camera_color/image_raw` | `sensor_msgs/Image` | `camera_topic` |
| 應用 -> MuJoCo（outbound） | `/cmd_vel` | `geometry_msgs/Twist` | `cmd_vel_topic` |

<a id="prerequisites"></a>
## 前置需求

- Docker（範例都在官方 `ros:jazzy` image 內執行，host 不需要裝
  ROS 2）。

<a id="build"></a>
## 建置

在本目錄（`example/ros2/`）執行：

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy \
  bash -c 'source /opt/ros/jazzy/setup.bash && colcon build'
```

`colcon` 會在 `src/` 下找到兩個套件並建置。產物落在 `build/`、`install/`、
`log/`（皆已 gitignore）。

<a id="lint-and-test"></a>
## Lint 與測試

`ament_lint` 透過 `colcon test` 執行（標準 ROS 2 流程）：

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  colcon build &&
  colcon test &&
  colcon test-result --all'
```

乾淨的執行會回報 `0 errors, 0 failures`（C++ 的 `cppcheck` linter 會被
skip，因為 base image 沒有那個選用工具 -- 那是 skip，不是 failure）。

<a id="run-with-mujoco"></a>
## 連接 MuJoCo 場景

[倉庫感測器實測結果與指令](../README.zh-TW.md#warehouse-sensors)

```bash
docker run --rm --name camera-bot -e MJ_IO_PLUGIN=mujoco_ros_io:setup \
  ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46 \
  mj-up scene /opt/mujoco/example/camera_bot.yaml
```

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "camera-bot:$profile" "$profile_dir/fastdds.xml"
docker run --rm --network container:camera-bot \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  source install/setup.bash &&
  ros2 run example_app_py camera_subscriber'
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```

每收到一張相機影像，你會看到一行 `[FRAME OK]` log。在另一個容器發布
運動指令：

```bash
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
profile_dir="$(mktemp -d)"
docker cp "camera-bot:$profile" "$profile_dir/fastdds.xml"
docker run --rm --network container:camera-bot \
  -v "$profile_dir/fastdds.xml:$profile:ro" -e FASTRTPS_DEFAULT_PROFILES_FILE="$profile" \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  source install/setup.bash &&
  ros2 run example_app_py cmd_vel_publisher'
rm -f "$profile_dir/fastdds.xml"
rmdir "$profile_dir"
```

每一行 `[CMD_VEL OK]` 表示節點已發布一筆 Twist。C++ 套件使用相同的參數：
`ros2 run example_app_cpp camera_subscriber` /
`ros2 run example_app_cpp cmd_vel_publisher`。

CI 在 hosted ROS 容器內以 `colcon build` 與 `ament_lint` 驗證這些範本。

<a id="make-it-yours"></a>
## 改成你自己的

1. 把 `src/example_app_py` 或 `src/example_app_cpp` 複製成你自己的名字。
2. 改套件名：目錄、`package.xml` 的 `name`，以及（Python）`setup.py` 的
   `package_name` ／內層模組目錄，或（C++）`CMakeLists.txt` 的
   `project()`。
3. 將 `camera_topic` 和 `cmd_vel_topic` 設為場景使用的 topic。
4. 把節點內容換成你的應用邏輯。

<a id="license"></a>
## 授權

Apache-2.0。見 [LICENSE](../../LICENSE)。

<a id="translations"></a>
## 翻譯

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)
