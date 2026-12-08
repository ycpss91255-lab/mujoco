# ADR 0005 — 編譯後的 MJCF 決定物理選項

[English](0005-mjcf-physics-options.md) · [繁體中文](0005-mjcf-physics-options.zh-TW.md) · [简体中文](0005-mjcf-physics-options.zh-CN.md) · [日本語](0005-mjcf-physics-options.ja.md)

## 背景

不同模型可能需要不同的時間步長、積分器及約束求解器。若由容器統一套用預設值，同一份 MJCF 透過此儲存庫載入時的行為就可能改變。

## 決策

使用編譯後 MJCF 的物理選項。直接執行模型時，可按需在模型的 `<option>` 中指定 `timestep`、`integrator` 和 `solver`。若透過場景 YAML 執行，重現結果時應檢查組裝後的 MJCF 或其編譯選項。組裝器建立父層 `MjSpec` 並附加子模型。場景 YAML 沒有場景層級的求解器、積分器或時間步長設定。[MuJoCo XML 參考](https://mujoco.readthedocs.io/en/3.12.0/XMLreference.html#option)

## 影響

比較物理執行結果時，記錄最終模型、引擎版本及有效選項。需要明確指定全域物理選項的實驗，請直接使用 MJCF 入口。
