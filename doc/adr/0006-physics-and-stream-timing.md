# ADR 0006 — Physics and stream timing

[English](0006-physics-and-stream-timing.md) · [繁體中文](0006-physics-and-stream-timing.zh-TW.md) · [简体中文](0006-physics-and-stream-timing.zh-CN.md) · [日本語](0006-physics-and-stream-timing.ja.md)

## Context

A physics step advances simulation time. Browser updates can arrive at a different rate, and host scheduling delays can affect both.

## Decision

The default scene loop schedules `mj_step` against a monotonic clock using the model timestep. It bounds catch-up after a host stall. The stream uses a separate publication schedule limited by `MJ_WS_RATE_HZ`. Each WebSocket state packet carries the simulator's `data.time`. The browser draws the received state.

## Consequences

Measure physics progress using simulation time or completed steps. Measure stream delivery and browser frame rate independently. Changing the publication limit leaves the model timestep unchanged. Host stalls can leave simulation time behind wall-clock time.
