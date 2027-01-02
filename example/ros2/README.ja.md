# example/ros2 -- アプリ側 ROS 2 テンプレート

これらの ROS 2 Jazzy ノードは MuJoCo シーンのカメラ画像を購読し、`/cmd_vel` に速度指令を配信します。

これが「ROS 2 デフォルトの双方向トポロジー」を構造として体現したもの
です。フレームワークが MuJoCo 側のブリッジ配線を担い、
アプリのロジックはこちらの標準 ROS 2 パッケージに置きます。

言語を選べるよう、2 つのテンプレートを用意しています。

| パッケージ | Build type | 言語 | ノード |
|---|---|---|---|
| [`src/example_app_py`](src/example_app_py/) | `ament_python` | Python | `camera_subscriber`、`cmd_vel_publisher` |
| [`src/example_app_cpp`](src/example_app_cpp/) | `ament_cmake` | C++ | `camera_subscriber`、`cmd_vel_publisher` |

どちらも「最小限だが本物」です。colcon でビルドでき、`ament_lint` がクリーン
です。1 つコピーして名前を変え、ノードの中身を自分のロジックに置き換えて
ください。

<a id="topics"></a>
## トピック

次の表はノードのデフォルト値です。シーンのカメラが別の名前空間を使う場合は、`camera_topic` にその画像トピックを指定してください。例えば Jetbot の統合テスト用シーンでは `/jetbot/camera_color/image_raw` を使います。

| 方向 | トピック | 型 | ROS 2 パラメータ |
|---|---|---|---|
| MuJoCo -> アプリ（inbound） | `/robot_camera_color/image_raw` | `sensor_msgs/Image` | `camera_topic` |
| アプリ -> MuJoCo（outbound） | `/cmd_vel` | `geometry_msgs/Twist` | `cmd_vel_topic` |

<a id="prerequisites"></a>
## 前提条件

- Docker（サンプルは公式 `ros:jazzy` イメージ内で実行するので、ホストに
  ROS 2 をインストールする必要はありません）。

<a id="build"></a>
## ビルド

このディレクトリ（`example/ros2/`）で実行します。

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy \
  bash -c 'source /opt/ros/jazzy/setup.bash && colcon build'
```

`colcon` は `src/` 配下の 2 パッケージを検出してビルドします。成果物は
`build/`、`install/`、`log/`（いずれも gitignore 済み）に出力されます。

<a id="lint-and-test"></a>
## Lint とテスト

`ament_lint` は `colcon test`（標準 ROS 2 の流れ）で実行します。

```bash
docker run --rm -v "$PWD":/ws -w /ws ros:jazzy bash -c '
  source /opt/ros/jazzy/setup.bash &&
  colcon build &&
  colcon test &&
  colcon test-result --all'
```

クリーンな実行は `0 errors, 0 failures` を報告します（C++ の `cppcheck`
linter は base イメージにオプションツールが無いため skip されます -- これは
skip であり failure ではありません）。

<a id="run-with-mujoco"></a>
## MuJoCo シーンに接続する

[倉庫のセンサー実測値とコマンド](../README.ja.md#warehouse-sensors)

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

カメラフレームを受信するたびに `[FRAME OK]` のログが 1 行出ます。別の
コンテナで動作指令を配信します。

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

`[CMD_VEL OK]` の各行はノードが Twist を配信したことを示します。C++ パッケージでも同じパラメータを使います。
`ros2 run example_app_cpp camera_subscriber` /
`ros2 run example_app_cpp cmd_vel_publisher`。

CI はホスト上の ROS コンテナで `colcon build` と `ament_lint` を実行してテンプレートを検証します。

<a id="make-it-yours"></a>
## 自分用にする

1. `src/example_app_py` または `src/example_app_cpp` を自分の名前にコピー
   します。
2. パッケージ名を変更します。ディレクトリ、`package.xml` の `name`、
   さらに（Python）`setup.py` の `package_name` ／内側のモジュール
   ディレクトリ、または（C++）`CMakeLists.txt` の `project()`。
3. `camera_topic` と `cmd_vel_topic` にシーンで使うトピックを指定します。
4. ノードの中身を自分のアプリロジックに置き換えます。

<a id="license"></a>
## ライセンス

Apache-2.0。[LICENSE](../../LICENSE) を参照してください。

<a id="translations"></a>
## 翻訳

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)
