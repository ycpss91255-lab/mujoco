# Deliver the viewer as a pinned image

Accepted. The post-run hook for a detached stream stage starts
`ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea`. The per-project
name gives the stop hook a deterministic cleanup target. Releases of the
simulator and viewer remain independent and share the mjviz.v1 contract.
`MJ_VIEWER_IMAGE` permits a local image during release preparation.
