# MuJoCo 物理仿真背景

[English](CONTEXT.md) · [繁體中文](CONTEXT.zh-TW.md) · [简体中文](CONTEXT.zh-CN.md) · [日本語](CONTEXT.ja.md)

- **MJCF** 是 MuJoCo 的模型格式。直接加载的 MJCF 入口定义运行器使用的编译模型。场景 YAML 是本仓库的组装配方，将模型、位姿和环境几何组合成 MJCF。
- **物理步进** 是通过 `mj_step` 更新引擎。编译模型的时间步长是每一步增加的仿真秒数。积分器推进状态，求解器处理接触等约束。
- **流更新** 是发送给浏览器的仿真状态快照。仿真秒数、服务器发布频率和浏览器重绘频率各不相同。

## 决策

- [ADR 0005 — 编译后的 MJCF 决定物理选项](adr/0005-mjcf-physics-options.zh-CN.md)
- [ADR 0006 — 物理步进与流时序](adr/0006-physics-and-stream-timing.zh-CN.md)
