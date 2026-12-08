# MuJoCo verification evidence

These independent parity reports cover the MuJoCo simulator and its integration with the browser sidecar. Verdicts apply to the revisions recorded in each report.

| Round | Verifier | Date | Items | Verdict summary | Round file |
| --- | --- | --- | --- | --- | --- |
| Initial parity | Claude | 2026-12-08 | Run/exec, scene YAML, sensors, CI, docs | Live stream passed. Ctrl-C orphaned the workload and IMU discovery failed. | [Verdict](parity_claude.md) |
| Initial parity | Codex | 2026-12-08 | Lifecycle, staging, sensors, ROS, visual gates | Live checks passed with a local viewer. Cleanup, visibility, and sensor coverage gaps remained. | [Verdict](parity_codex.md) |
| R3 re-verification | Codex | 2026-12-08 | Ctrl-C, IMU, visibility, cleanup, frozen-sim gates | Targeted fixes passed. Operator-volume warnings, pull guidance, and docs remained open. | [Verdict](reverify_parity_codex.md) |
| R4 re-verification | Claude | 2026-12-08 | Wrapper flags, pull guidance, volume warnings, operator docs | Volume warnings and operator docs passed. Equals-form wrapper and pull diagnostics stayed open. | [Verdict](reverify_r4_parity_claude.md) |
| R5 re-verification | Codex | 2026-12-08 | Equals-form wrapper, pull failures, license, translated env tables | All four MuJoCo items fixed. Live stream passed using a local viewer override. | [Verdict](reverify_r5_sim_codex.md) |

The evidence directory contains browser captures and redacted logs. The two pendulum captures show the scene two seconds apart after the workload started.
