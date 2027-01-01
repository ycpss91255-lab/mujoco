# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

此开发容器使用 MuJoCo 3.12.0。stream 阶段运行物理仿真，通过同一个 HTTP/WebSocket 端口提供模型资源和状态。浏览器查看器通过 WASM 加载相同的 MJCF 并绘制接收到的状态。

<a id="prerequisites"></a>
## 前置条件

请在主机安装 Git、Bash、Python 3、`just`、带 Compose 插件的 Docker Engine，以及 `curl`。流传输和检出冒烟测试、浏览器视觉测试及查看器录制均使用主机上的 `curl`。

若要达到 60 fps，请使用启用硬件加速 WebGL 的浏览器。软件 WebGL 的画面刷新率可能较低。

<a id="release-image"></a>
## 发布镜像

从 `v0.1.0-rc1` 起，每个发布标签都会将 `stream` 镜像发布到 `ghcr.io/ycpss91255-lab/mujoco:<tag>`。要固定版本，请将 GitHub 发布说明中的完整镜像引用复制到 Dockerfile 的 `FROM` 中，或直接拉取镜像。请将下方的 `<digest>` 替换为 `sha256:` 后的 64 位十六进制数字。

```sh
docker pull 'ghcr.io/ycpss91255-lab/mujoco@sha256:<digest>'
```

<a id="run"></a>
## 运行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

流传输镜像会将完整的 Git commit SHA 写入 OCI 标签 `org.opencontainers.image.revision` 和环境变量 `MUJOCO_REVISION`。直接使用 `docker build --target stream` 时，请传入 `--build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)"`。如果缺少 SHA 或格式错误，构建会失败。标签和环境变量记录的是 `HEAD` 所指的提交，不反映未提交的更改。

`devel` 提供开发 shell，`gui` 通过 X11 启动 MuJoCo simulate，`headless` 无界面运行物理仿真，`stream` 还提供资源与状态流。

`gui`、`headless` 和 `stream` 容器启动后先待命。执行上述 exec 命令启动仿真后，访问 `http://127.0.0.1:5174/` 查看。用 `just docker stop` 移除容器和查看器。

每个 checkout 可用隔离命令获得独立的镜像和 Compose 项目。同一主机上的实例须使用不同的串流端口、查看器端口和 ROS 使用的 `ROS_DOMAIN_ID`。复制 `setup.mujoco_sample.toml` 可只读挂载 `sim_asset/`，并让 `MJ_MODEL` 从 `MODEL_PATH` 搜索模型。ROS 日志保存在 `ros/log/`。

<a id="scenes-and-drivers"></a>
## 场景与驱动程序

```bash
just docker run -t headless -d
just run scene example/models/pendulum/pendulum.xml
# With a detached stream container:
MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
```

先构建对应阶段。`--driver path.py` 可加载一个 `MjDriver` 子类，其 `MODEL` 优先于命令行路径。可覆盖 `setup(model, data)`、`main()` 和 `shutdown()`。流式循环需要让出事件循环。SIGINT 和 SIGTERM 会设置 `_should_quit`。

场景 YAML 可以使用绝对路径、相对于 `MODEL_PATH` 或 YAML 的路径，以及 `package://pkg/path.xml`。位置以米表示，RPY 以度表示。物体支持 `count`、`spacing` 和 `mobility`。使用 `variant` 选择 `model.<variant>.xml`。传感器由 MJCF 定义。组装后的 MJCF 和资源保存在临时目录中。

<a id="python-output"></a>
## Python 输出

`MJ_OUTPUT_MODE=python` 使用 Python 回调。通过 `self.output.register(callback, ("rgb", "joint_state"))` 订阅输出。启动容器前在 `.env.local` 设置 `MJ_IO_PLUGIN=module:function`。插件在 `setup` 前接收 `model, data, config`。

同时具有加速度计和陀螺仪的站点会输出 IMU 数据。如果同一站点没有 `framequat`，则 `orientation` 为 `None`。ROS 桥接器应按照 REP-145 设置 `orientation_covariance[0] = -1`，表示姿态未知。

要推动地上的托盘，请在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 镜像层设置 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 并启动仓库场景，再从另一个终端通过 `/cmd_vel` 发送前进速度。 [`warehouse_pushback.yaml`](../example/README.zh-CN.md#warehouse-pushback)

[仓库传感器实测结果和命令](../example/README.zh-CN.md#warehouse-sensors)

```text
ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc3@sha256:b9727111183f4575fea6978397a493c26979695d0686be29efe3d31125422d4e
```

未指定插件时，不设置 `MJ_ROS` 或将其设为 `0` 即可不使用 ROS。`MJ_ROS=1` 会阻止启动。

<a id="stream-configuration"></a>
## 流配置

默认使用随附的单摆模型。将转换后的 MJCF 放入 `models/` 并用 `MJ_MODEL` 指定入口文件。模型依赖文件须位于入口文件所在目录内。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MJ_MODEL` | 随附的单摆 | MJCF 入口文件 |
| `MODEL_PATH` | 空 | 以冒号分隔的 MJCF 和 Scene YAML 资产搜索路径 |
| `MJ_STREAM` | stream 阶段为 `1`，其他阶段为 `0` | 设为 `1` 时，`just run scene` 会提供状态流 |
| `MJ_OUTPUT_MODE` | `python` | Python 回调输出模式，支持值为 `python` |
| `MJ_WS_BIND` | IPv4 回环地址 | HTTP 和 WebSocket 监听地址。设置 `network.public_ip` 后，后台启动钩子会监听所有 IPv4 接口（`all`）。可用此变量指定 IPv4 地址或 `all` 覆盖该设置。 |
| `MJ_WS_PORT` | `9010` | HTTP 和 WebSocket 端口 |
| `MJ_WS_RATE_HZ` | `60` | 每个客户端的最高帧率（1–1000 的整数） |
| `MJ_WS_AUTH_KEY` | 空 | 可选的 WebSocket 首条消息认证密钥 |
| `MJ_IO_PLUGIN` | 空 | 可选的 Python I/O 插件 (`module:function`) |
| `MJ_WS_HOST` | `127.0.0.1` | 未设置 `network.public_ip` 时供浏览器连接的模拟器主机 |
| `SERVE_PORT` | `5174` | 查看器的 HTTP 端口 |
| `MJ_VIEWER_IMAGE` | `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea` | 覆盖运行钩子使用的查看器镜像 |
| `MJ_SKIP_STREAM_POST_RUN` | `0` | 设为 `1` 可跳过后台流启动后的钩子 |
| `MJ_ALLOW_SHARED_IDENTITY` | `0` | 设为 `1` 可关闭工作副本的标识检查 |

查看器连接至 `ws://SIM_HOST:9010/ws`。

参阅[协议](PROTOCOL.md)、[测试](test/TEST.md)、[更新日志](changelog/CHANGELOG.md)和[组织设置](ORG_SETUP.md)。

复制 `config/host.yaml.example` 到 `config/host.yaml` 可配置浏览器连接主机、端口、更新速率和认证密钥。可在 `.env.local` 覆盖仿真参数。用 `MJ_VIEWER_IMAGE` 指定本地查看器镜像，或用 `MJ_SKIP_STREAM_POST_RUN=1` 跳过查看器启动。

### 串流安全

`MJ_WS_AUTH_KEY` 只保护 `/ws` 的 WebSocket 连接。任何能访问串流端口的人都无需密钥即可通过 HTTP 下载 `/model/manifest.json` 和 `/model/{path}`。

使用 `MJ_WS_BIND=all` 或 `network.public_ip` 向局域网开放串流前，请用防火墙限制访问，或只绑定到可信的网络接口。如果 `MJ_WS_HOST` 指向非回环地址，还需设置 `MJ_WS_BIND` 或 `network.public_ip`。否则，查看器会连接局域网地址，而串流服务只监听回环地址。

查看器容器使用主机网络，因此默认在所有网络接口上监听 `SERVE_PORT`（默认值为 `5174`）。该端口只提供查看器的静态文件。由于 JavaScript 包含配置的密钥，请同时限制对此端口的访问。

<a id="upstream-distribution"></a>
## 与 MuJoCo 官方发行版的差异

MuJoCo 3.12.0 官方发行版提供物理引擎和原生工具，上游也发布 Python 绑定。本仓库在 Ubuntu 24.04 容器中安装固定版本的上游 Python 软件包，并提供 `mj-up` 启动器、场景组装与驱动程序生命周期，以及通过 HTTP/WebSocket 传送状态的流和独立的浏览器查看器。GUI 阶段启动 MuJoCo 3.12.0 的 `simulate`。Python 阶段使用 pip 软件包 `mujoco==3.12.0`。[官方发行版](https://github.com/google-deepmind/mujoco/releases/tag/3.12.0)

构建和软件包定义 ([Dockerfile](../Dockerfile), [requirements.txt](../requirements.txt)).

<a id="stopping-a-workload"></a>
## 停止工作负载

如果使用 `just docker exec -t stream mj-up stream` 启动工作负载，请在同一终端按 Ctrl-C。TTY 会中断 `mj-up`，容器继续运行。`headless` 和 `gui` 也可用同样的方式停止。

在启动 `just run scene` 的交互式终端按 Ctrl-C。终端监督进程会把 SIGTERM 传给驱动程序，默认循环会退出并清理资源，后台容器可继续运行其他场景。自定义循环必须检查 `_should_quit` 并返回。如果工作负载在非交互式终端启动，或需要停止整个 checkout，请在该 checkout 执行 `just docker stop`，以移除其容器和查看器。

<a id="caches"></a>
## 缓存

| 缓存 | 位置 | 清除方式 |
| --- | --- | --- |
| Docker 构建层 | 主机上的 Docker builder 存储空间 | 运行 `just docker prune --builder` 删除符合默认 `until=24h` 筛选条件的未使用构建缓存。该命令作用于整个 Docker 守护进程，包括其他 checkout 的缓存。使用 `just docker prune --builder --dry-run` 预览。 |
| Python 字节码 | 导入模块旁的 `__pycache__/`，包括绑定挂载中的模块 | 停止工作负载后，删除 checkout 中生成的 `__pycache__/` 目录。 |
| pytest 状态 | pytest 根目录的 `.pytest_cache/`，通常位于 checkout | 运行 pytest 时加上 `--cache-clear`，或删除该目录。 |

构建镜像时，Python 软件包以 `--no-cache-dir` 安装。场景 YAML 组装使用 `mj-scene-*` 临时目录，驱动程序正常关闭时会移除。

| 持久化挂载 | 主机 | 容器 | 用途与清理方式 |
| --- | --- | --- | --- |
| ROS 日志（持久化绑定挂载） | `${WS_PATH}/ros/log` | `~/.ros/log` | 容器移除后，ROS 节点日志仍保存在主机上。工作负载停止后，可以从主机目录删除旧日志文件。 |

<a id="physics"></a>
## 物理仿真

[物理仿真背景](CONTEXT.zh-CN.md)说明术语，以及模型选项和运行时序的决策。

物理实验见 [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test)。[复现指南](https://github.com/ycpss91255-lab/mujoco_physics_test/blob/main/doc/experiments/REPRODUCE.md)列出驱动程序、输入和检查项。

<a id="related-repositories"></a>
## 相关仓库

| 仓库 | 用途 |
| --- | --- |
| [mujoco_web_viewer](https://github.com/ycpss91255-lab/mujoco_web_viewer) | MuJoCo 状态流的浏览器查看器。 |
| [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) | 用于仿真时间、关节和传感器的 ROS 2 接口。 |
| [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) | 可复现的 MuJoCo 物理实验。 |

<a id="container-permissions"></a>
## 容器权限

容器使用与主机相同的 UID 运行。默认关闭特权模式。在 `setup.local.toml` 中添加工作负载所需的设备映射及权限。如需特权模式，可在 `[security]` 中设置 `privileged = true`。

```toml
[[devices.bindings]]
path = "/dev/video0:/dev/video0"

[[security.cap_add]]
cap = "NET_ADMIN"
```

<a id="smoke-tests"></a>
## 冒烟测试

串流测试检查 WebSocket 状态、模型资产和认证。`script/ci/ros_example.sh` 使用 `mujoco_ros_io v0.1.0-rc3` 检查 ROS 话题。无界面测试检查仿真时间是否推进，以及 Ctrl-C 是否停止工作负载。

```bash
bash script/ci/stream_smoke.sh
bash script/ci/headless_smoke.sh --check-frozen
```

<a id="testing-toolkit"></a>
## 测试工具

构建测试镜像时会运行 ShellCheck、Hadolint 和 Bats。使用镜像中的 MuJoCo 和 Python 环境运行 pytest。浏览器与 ROS 测试请参阅[测试指南](test/TEST.md)。

```bash
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
```

<a id="pr-checklist"></a>
## PR 检查清单

在本地运行 `bash script/ci/record_demo.sh` 录制结果。创建 PR 时用 `gh pr create --attach .demo-artifacts/demo.mp4` 附加 MP4，更新 PR 时用 `gh pr edit --attach .demo-artifacts/demo.mp4`。在 PR 正文中加入 `./demo.mp4`。参阅[录制说明](test/TEST.md)。
