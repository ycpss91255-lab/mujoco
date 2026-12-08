# ADR 0005 — 编译后的 MJCF 决定物理选项

[English](0005-mjcf-physics-options.md) · [繁體中文](0005-mjcf-physics-options.zh-TW.md) · [简体中文](0005-mjcf-physics-options.zh-CN.md) · [日本語](0005-mjcf-physics-options.ja.md)

## 背景

不同模型可能需要不同的时间步长、积分器和约束求解器。如果由容器统一应用预设，同一份 MJCF 通过本仓库加载时的行为就可能改变。

## 决策

使用编译后 MJCF 的物理选项。直接运行模型时，可按需在模型的 `<option>` 中指定 `timestep`、`integrator` 和 `solver`。通过场景 YAML 运行时，复现结果应检查组装后的 MJCF 或其编译选项。组装器创建父级 `MjSpec` 并附加子模型。场景 YAML 没有场景级的求解器、积分器或时间步长设置。[MuJoCo XML 参考](https://mujoco.readthedocs.io/en/3.12.0/XMLreference.html#option)

## 影响

比较物理运行结果时，记录最终模型、引擎版本和生效选项。需要显式指定全局物理选项的实验，请直接使用 MJCF 入口。
