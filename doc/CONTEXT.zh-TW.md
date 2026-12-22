# MuJoCo 物理模擬背景

[English](CONTEXT.md) · [繁體中文](CONTEXT.zh-TW.md) · [简体中文](CONTEXT.zh-CN.md) · [日本語](CONTEXT.ja.md)

- **MJCF** 是 MuJoCo 的模型格式。直接載入的 MJCF 入口定義執行器使用的編譯模型。場景 YAML 是此儲存庫的組裝配方，將模型、姿態及環境幾何組合為 MJCF。
- **物理步進** 是透過 `mj_step` 更新引擎。編譯模型的時間步長是每一步增加的模擬秒數。積分器推進狀態，求解器處理接觸等約束。
- **串流更新** 是傳送給瀏覽器的模擬狀態快照。模擬秒數、伺服器發布頻率和瀏覽器重繪頻率各有不同。

## 決策

- [ADR 0005 — 編譯後的 MJCF 決定物理選項](adr/0005-mjcf-physics-options.zh-TW.md)
- [ADR 0006 — 物理步進與串流時序](adr/0006-physics-and-stream-timing.zh-TW.md)
