# Idle runtime stages and explicit workloads

Accepted. The GUI, headless and stream stages start with `sleep infinity`
under init. Starting a container creates the environment and mounts.
Explicit exec commands start workloads using `mj-up` or `just run scene`.
Operators can stop a workload and start a different model in the same
container. The stream workload reports readiness at `/healthz`.
