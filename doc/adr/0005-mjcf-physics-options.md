# ADR 0005 — Physics options belong to the compiled MJCF

[English](0005-mjcf-physics-options.md) · [繁體中文](0005-mjcf-physics-options.zh-TW.md) · [简体中文](0005-mjcf-physics-options.zh-CN.md) · [日本語](0005-mjcf-physics-options.ja.md)

## Context

Models may require different timesteps, integrators, and constraint solvers. A container-wide preset would make the same MJCF behave differently when loaded through this repository.

## Decision

Use the physics options of the compiled MJCF. For direct model runs, specify `timestep`, `integrator`, and `solver` in the model's `<option>` when needed. For Scene YAML runs, inspect the assembled MJCF or its compiled options when reproducing results. The assembler creates a parent `MjSpec` and attaches child models. Scene YAML has no scene-level solver, integrator, or timestep setting. [MuJoCo XML reference](https://mujoco.readthedocs.io/en/3.12.0/XMLreference.html#option)

## Consequences

Record the final model, engine version, and effective options when comparing physics runs. Use a direct MJCF entry when an experiment needs explicit global physics options.
