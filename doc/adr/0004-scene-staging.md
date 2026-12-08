# Stage assembled scenes under one model root

Accepted. The driver uses MjSpec to attach assets and writes the generated
MJCF and file dependencies under a temporary directory. The server can
use the same mjviz.v1 manifest and access restrictions for both a staged
scene and a direct MJCF entry. The directory lives as long as the workload.
