# Deliver the viewer as a pinned image

Accepted. The post-run hook for a detached stream stage starts
`ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1`. The per-project
name gives the stop hook a deterministic cleanup target. Releases of the
simulator and viewer remain independent and share the mjviz.v1 contract.
`MJ_VIEWER_IMAGE` permits a local image during release preparation.
