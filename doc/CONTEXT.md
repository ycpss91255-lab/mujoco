# MuJoCo physics context

[English](CONTEXT.md) · [繁體中文](CONTEXT.zh-TW.md) · [简体中文](CONTEXT.zh-CN.md) · [日本語](CONTEXT.ja.md)

- **MJCF** is MuJoCo's model format. A direct MJCF entry defines the compiled model used by the runner. Scene YAML is a repository-level recipe that assembles an MJCF from models, poses, and environment geometry.
- **Physics step** is an engine update via `mj_step`. The compiled model's timestep is the increment in simulation seconds per step. The integrator advances state, and the solver handles constraints such as contacts.
- **Stream update** is a snapshot of the simulator state sent to the browser. Simulation seconds, server publication cadence, and browser redraw cadence are distinct.

## Decisions

- [ADR 0005 — Physics options belong to the compiled MJCF](adr/0005-mjcf-physics-options.md)
- [ADR 0006 — Physics and stream timing](adr/0006-physics-and-stream-timing.md)
