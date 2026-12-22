# ADR 0006 — 物理步进与流时序

[English](0006-physics-and-stream-timing.md) · [繁體中文](0006-physics-and-stream-timing.zh-TW.md) · [简体中文](0006-physics-and-stream-timing.zh-CN.md) · [日本語](0006-physics-and-stream-timing.ja.md)

## 背景

物理步进会推进仿真时间。浏览器更新可使用不同频率，主机调度延迟可能影响两者。

## 决策

默认场景循环根据模型时间步长，使用单调时钟调度 `mj_step`。主机停顿后，循环限制追赶范围。流使用独立的发布调度，并受 `MJ_WS_RATE_HZ` 限制。每个 WebSocket 状态包都携带仿真器的 `data.time`。浏览器绘制收到的状态。

## 影响

使用仿真时间或已完成步数衡量物理进度。分别测量流传输与浏览器帧率。更改发布上限时，模型时间步长保持原值。主机停顿可能使仿真时间落后于实际时间。
