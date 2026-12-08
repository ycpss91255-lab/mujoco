# ADR 0006 — 物理步進與串流時序

[English](0006-physics-and-stream-timing.md) · [繁體中文](0006-physics-and-stream-timing.zh-TW.md) · [简体中文](0006-physics-and-stream-timing.zh-CN.md) · [日本語](0006-physics-and-stream-timing.ja.md)

## 背景

物理步進會推進模擬時間。瀏覽器更新可採用不同頻率，主機排程延遲可能影響兩者。

## 決策

預設場景迴圈依模型時間步長，使用單調時鐘安排 `mj_step`。主機停頓後，迴圈限制補跑範圍。串流使用獨立的發布排程，並受 `MJ_WS_RATE_HZ` 限制。每個 WebSocket 狀態封包都帶有模擬器的 `data.time`。瀏覽器繪製收到的狀態。

## 影響

使用模擬時間或已完成步數衡量物理進度。分別量測串流傳輸與瀏覽器畫面更新率。變更發布上限時，模型時間步長維持原值。主機停頓可能使模擬時間落後於實際時間。
