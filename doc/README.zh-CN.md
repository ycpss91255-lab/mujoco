# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

此开发容器使用 ROS 2 Jazzy 和 MuJoCo 3.12.0。stream 阶段运行物理仿真，通过同一个 HTTP/WebSocket 端口提供模型资源和状态。浏览器查看器通过 WASM 加载相同的 MJCF 并绘制接收到的状态。

## 运行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

`devel` 提供开发 shell，`gui` 通过 X11 启动 MuJoCo simulate，`headless` 无界面运行物理仿真，`stream` 还提供资源与状态流。

`gui`、`headless` 和 `stream` 容器启动后先待命。执行上述 exec 命令启动仿真后，访问 `http://127.0.0.1:5174/` 查看。用 `just docker stop` 移除容器和查看器。

每个 checkout 可用隔离命令获得独立的镜像和 Compose 项目。同一主机上的实例须使用不同的串流端口、查看器端口和 ROS 使用的 `ROS_DOMAIN_ID`。复制 `setup.mujoco_sample.toml` 可只读挂载 `sim_asset/`，并让 `MJ_MODEL` 从 `MODEL_PATH` 搜索模型。ROS 日志保存在 `ros/log/`。

## 流配置

默认使用随附的单摆模型。将转换后的 MJCF 放入 `models/` 并用 `MJ_MODEL` 指定入口文件。模型依赖文件须位于入口文件所在目录内。

`MJ_WS_PORT` 默认为 9010，`MJ_WS_RATE_HZ` 默认为 60（整数 1–1000）。`MJ_WS_AUTH_KEY` 设置 WebSocket 首条消息的验证密钥，`MJ_ROS=1` 启用 `/clock` 和 `/joint_states`。查看器连接至 `ws://SIM_HOST:9010/ws`。

参阅[协议](PROTOCOL.md)、[测试](test/TEST.md)、[更新日志](changelog/CHANGELOG.md)和[组织设置](ORG_SETUP.md)。

复制 `config/host.yaml.example` 到 `config/host.yaml` 可配置浏览器连接主机、端口、更新速率和认证密钥。可在 `.env.local` 覆盖仿真参数。用 `MJ_VIEWER_IMAGE` 指定本地查看器镜像，或用 `MJ_SKIP_STREAM_POST_RUN=1` 跳过查看器启动。

## PR 检查清单

在本地运行 `bash script/ci/record_demo.sh` 录制结果。创建 PR 时用 `gh pr create --attach .demo-artifacts/demo.mp4` 附加 MP4，更新 PR 时用 `gh pr edit --attach .demo-artifacts/demo.mp4`。在 PR 正文中加入 `./demo.mp4`。参阅[录制说明](test/TEST.md)。
