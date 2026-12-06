# mjviz.v1 — contract between `mujoco` (sim, owner) and `mujoco_web_viewer` (client)

Fixed here so the two repos can be built in parallel. The sim repo publishes this as doc/PROTOCOL.md
and is the source of truth after merge; any change bumps the version (mjviz.v2), never edits v1.

Transport: ONE TCP port (env `MJ_WS_PORT`, default 9010), HTTP/1.1 + WebSocket on the same server.
MuJoCo version: server physics AND viewer WASM are both exactly 3.12.0
(`ros-jazzy-mujoco-vendor` 3.12.0 / pip `mujoco==3.12.0` / npm `@mujoco/mujoco@3.12.0`).

HTTP (CORS: `Access-Control-Allow-Origin: *`, GET/HEAD only, no directory listing):
- `GET /model/manifest.json` -> 200 JSON
  `{"protocol":"mjviz.v1","mujoco_version":"3.12.0","entry":"<rel path of MJCF>",
    "files":["<rel path>", ...], "model_sha256":"<hex of sha256 over sorted (path, bytes) pairs>"}`
  `files` lists EVERY file the entry MJCF needs (includes, meshes, textures), entry included.
- `GET /model/<rel path>` -> 200 bytes for paths in `files` only; anything else 404; `..`, absolute
  paths, backslashes, NUL, percent-encoded traversal -> 400. Never serves outside the model root.
- `GET /healthz` -> 200 `ok` once the model is loaded and physics is stepping.

WebSocket at path `/ws`:
- If env `MJ_WS_AUTH_KEY` is set, the client's FIRST message must be text
  `{"type":"auth","key":"<key>"}`; wrong/missing within 5 s -> close code 4401. Key charset
  `[A-Za-z0-9._~-]{1,256}`. (Never pass the key in the URL.)
- Server then sends text `{"type":"hello","protocol":"mjviz.v1","model_sha256":"...","nq":N,
  "nmocap":M,"rate_hz":R,"timestep":T}`. Client must compare model_sha256 with the manifest it loaded;
  mismatch -> refetch manifest.
- Then binary state frames at `MJ_WS_RATE_HZ` (default 60; integer 1..1000), little-endian:
  offset 0  4 bytes ASCII "MJS1"
  offset 4  u32 seq (wraps)
  offset 8  f64 sim time (s)
  offset 16 u32 nq
  offset 20 u32 nmocap
  offset 24 f64[nq] qpos, then f64[3*nmocap] mocap_pos, then f64[4*nmocap] mocap_quat (w,x,y,z)
  Frame length MUST equal 24 + 8*(nq + 7*nmocap); client drops malformed frames and counts them.
- Model reload: server sends text `{"type":"model_changed","model_sha256":"..."}`; client refetches.
- Server -> client only otherwise; unknown client messages are ignored. Slow clients: server drops
  frames for that client (never buffers unboundedly) — latest state wins.
Viewer rendering rule: load the same MJCF in WASM, set qpos/mocap, run `mj_kinematics` (no stepping,
no physics in the browser), draw geoms from geom_xpos/geom_xmat.

## Implementation details

The server frames each sorted UTF-8 path and its file bytes with two unsigned
little-endian 64-bit lengths (path length, file length) before hashing. Each
part is concatenated as the two lengths, the path bytes, then the file bytes.
Paths are relative to the entry MJCF directory. Keep every dependency inside
that directory. The server compiles and serves the same immutable byte snapshot.

Send SIGHUP to the stream process to reload a changed model and its assets.
A successful reload resets simulation time and broadcasts the new hash.
A failed reload keeps the previous snapshot. A viewer that receives
model_changed should refetch and reconnect to obtain the new dimensions.

Protocol changes require a new version.
