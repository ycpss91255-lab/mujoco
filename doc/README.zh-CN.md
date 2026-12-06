# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

此开发容器使用 ROS 2 Jazzy 和 MuJoCo 3.12.0。stream 阶段运行物理仿真，通过同一个 HTTP/WebSocket 端口提供模型资源和状态。浏览器查看器通过 WASM 加载相同的 MJCF 并绘制接收到的状态。

## 运行

```bash
just docker setup apply
just docker build
just docker run -t stream
```

`devel` 提供开发 shell，`gui` 通过 X11 启动 MuJoCo simulate，`headless` 无界面运行物理仿真，`stream` 还提供资源与状态流。

## 流配置

默认使用随附的单摆模型。将转换后的 MJCF 放入 `models/` 并用 `MJ_MODEL` 指定入口文件。模型依赖文件须位于入口文件所在目录内。

`MJ_WS_PORT` 默认为 9010，`MJ_WS_RATE_HZ` 默认为 60（整数 1–1000）。`MJ_WS_AUTH_KEY` 设置 WebSocket 首条消息的验证密钥，`MJ_ROS=1` 启用 `/clock` 和 `/joint_states`。查看器连接至 `ws://SIM_HOST:9010/ws`。

参阅[协议](PROTOCOL.md)、[测试](test/TEST.md)、[更新日志](changelog/CHANGELOG.md)和[组织设置](ORG_SETUP.md)。

## PR 检查清单

在本地运行 `bash script/ci/record_demo.sh` 录制结果。创建 PR 时用 `gh pr create --attach .demo-artifacts/demo.mp4` 附加 MP4，更新 PR 时用 `gh pr edit --attach .demo-artifacts/demo.mp4`。在 PR 正文中加入 `./demo.mp4`。参阅[录制说明](test/TEST.md)。
