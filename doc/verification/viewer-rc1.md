# MuJoCo viewer RC1 verification

Tested main at `90801d5b27e3fbb60e2cb2e9fb5a6228e73019f7` from a fresh clone on 2026-12-08. The MuJoCo stream stage served physics state and MJCF to the published `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1` browser sidecar.

The README checkout isolation command generated the unique project `mujoco-repo-b1be9b8e92df`. The documented host configuration assigned available ports 50403 (stream) and 34599 (viewer) to avoid collisions on the shared host. The launchers supplied their native labels, including the unique Compose project and the viewer's fixed `owner=mujoco-viewer` label. The first stop also reported reclaiming two orphaned networks via the base wrapper's automatic cleanup.

| Step | Command | RC | Result |
| --- | --- | --- | --- |
| 1. Fresh main checkout | `git clone --branch main … repo`, `git switch -c docs/viewer-rc1-test` | 0, 0 | Pass |
| 1. Clear local viewer tags | Filter `docker image ls`, then `docker rmi` each reference | 0 for each of eight tags | Pass. The RC1 tag was already absent (removal returned 1). The filtered list was empty afterward. |
| 2. Isolate and build | `./script/checkout_identity.sh isolate`, `just docker build -t stream` | 0; 1 then 0 | Pass on retry with workspace-local Buildx state. The first build hit a read-only Buildx activity directory. |
| 2. Run detached and pull | `MJ_VIEWER_IMAGE=ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 just docker run -t stream -d` | 0 | Pass. Docker reported downloading the tag. The stream and RC1 viewer containers were up. |
| 2. Pendulum | `just docker exec -t stream mj-up stream` | 0 | Pass. The stream health endpoint returned `ok`. |
| 2. Screenshots and motion | `python3 ../capture.py http://127.0.0.1:34599/ pendulum` with Playwright | 1 then 0 | Pass on retry with Chromium's NSS/NSPR libraries on its library path. Scene-ready, two screenshots 2.39 s apart, and 1.59% of canvas pixels changed by more than 15 in at least one color channel. |
| 2. Video | Playwright video recording, followed by FFmpeg H.264 encode and decode | 0 | Pass. 10.00 s, 640×480, 35,882 bytes, 250 decoded frames with 235 distinct hashes. Attached to the PR. |
| 2. Stop and verify | `just docker stop`, then project-filtered `docker ps -a` | 0, 0 | Pass. Empty output confirmed both containers were gone. |
| 2. Camera bot | Restart detached stream with RC1, then `MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml` and Playwright capture | 0 | Pass. The assembled `scene.xml` manifest was served and the viewer reached scene-ready. |
| 2. Final stop | `just docker stop`, then project-filtered `docker ps -a` | 0, 0 | Pass. Both containers were gone. |

## Screenshots

- [Pendulum, first capture](evidence/rc1/pendulum-1.png), 8,811 bytes.
- [Pendulum, second capture](evidence/rc1/pendulum-2.png), 8,565 bytes.
- [Camera bot](evidence/rc1/camera-bot.png), 6,344 bytes.

## Command transcript

The filtered image inventory uses `docker image ls --format '{{.Repository}}:{{.Tag}} {{.ID}}' | awk '/mujoco[-_]web[-_]viewer|mujoco-viewer/'`. The Playwright capture helper launched headless Chromium with SwiftShader at 640×480, waited for `[data-status="scene-ready"]` and a visible canvas, captured page PNGs, and checked canvas pixels for motion using `require_visible_motion` from the repository. It recorded a second page for at least 10.5 seconds after scene-ready. FFmpeg encoded the final 10 seconds. The foreground workloads exited cleanly after SIGTERM to the identified workload PID inside the isolated stream container.

<details>
<summary>Checkout and local image inventory</summary>

```text
$ git clone --branch main https://github.com/ycpss91255-lab/mujoco.git repo
Cloning into 'repo'...
[exit 0]

$ git switch -c docs/viewer-rc1-test
Switched to a new branch 'docs/viewer-rc1-test'
[exit 0]

$ git log -1 --format=%H\ %s
90801d5b27e3fbb60e2cb2e9fb5a6228e73019f7 Merge pull request #7 from ycpss91255-lab/fix/cleanup-r5
[exit 0]

$ git branch --show-current
docs/viewer-rc1-test
[exit 0]

$ list
parity-codex-679669/mujoco_web_viewer:example-test e21235ca1e42
parity-codex-679669/mujoco_web_viewer:example fdd7124bfe7c
parity-codex-679669/mujoco_web_viewer:e2e-test 4cdf94669725
parity-codex-679669/mujoco_web_viewer:runtime-test 87e31860484e
parity-codex-679669/mujoco_web_viewer:runtime 949e9780ddd8
parity-codex-679669/mujoco_web_viewer:devel-test 1cbd034eeaba
mujoco-viewer:parity-r2-679669 9daf7a426e3f
mujoco-viewer:parity-r1-679669 73f6dc6ededf
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:example-test
Untagged: parity-codex-679669/mujoco_web_viewer:example-test
Deleted: sha256:e21235ca1e42fde54b92b75223fbfe2dd4de49d4cb82c69d5d81ca7539188ab4
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:example
Untagged: parity-codex-679669/mujoco_web_viewer:example
Deleted: sha256:fdd7124bfe7c35c79359e6353c317904431b6cd947a87d10e66dc2dcec3c3e4f
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:e2e-test
Untagged: parity-codex-679669/mujoco_web_viewer:e2e-test
Deleted: sha256:4cdf9466972588d342deec8cdfeb652539b1abf55aef20d0b36d6ebbcbf9e1b7
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:runtime-test
Untagged: parity-codex-679669/mujoco_web_viewer:runtime-test
Deleted: sha256:87e31860484e77908e57628633179436e1c36a6ecda404576824df828746cdc6
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:runtime
Untagged: parity-codex-679669/mujoco_web_viewer:runtime
Deleted: sha256:949e9780ddd8821f3d33c6d22e8622c7f82afe6b4d50bf4bc27445591c6b74d0
[exit 0]

$ docker rmi parity-codex-679669/mujoco_web_viewer:devel-test
Untagged: parity-codex-679669/mujoco_web_viewer:devel-test
Deleted: sha256:1cbd034eeaba5bb5e9ec3cd13801e0a6afdccdd64300ccf1dfae3988dc2c3bc2
[exit 0]

$ docker rmi mujoco-viewer:parity-r1-679669
Untagged: mujoco-viewer:parity-r1-679669
Deleted: sha256:73f6dc6ededf90ee3215e78712adb8bfbd443c50bf2d02b6ca6cc3f2102092e5
[exit 0]

$ docker rmi mujoco-viewer:parity-r2-679669
Untagged: mujoco-viewer:parity-r2-679669
Deleted: sha256:9daf7a426e3f2c1984a838e0dcae1abb1a12764463121962e5f881d24fd7c419
[exit 0]

$ docker rmi ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1
Error response from daemon: No such image: ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1
[exit 1]

$ list
[exit 0]
```

</details>

<details>
<summary>Host port allocation</summary>

```text
$ python3 ../ports.py
50403 34599
[exit 0]
```

</details>

<details>
<summary>README build attempt</summary>

```text
$ ./script/checkout_identity.sh isolate
Checkout overrides are in /tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/setup.local.toml
[exit 0]

$ just docker build -t stream
./script/build.sh "$@"
{"timestamp":"2026-12-08T11:14:26.414223Z","severity_text":"INFO","severity_number":9,"body":"build_bootstrap","attributes":{"service.name":"build","service.lang":"bash","code.filepath":"/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/.base/dist/script/docker/wrapper/../lib/wrapper.sh","code.lineno":640,"thread.id":"27","display":"First run — bootstrapping..."}}
{"timestamp":"2026-12-08T11:14:40.112848Z","severity_text":"WARN","severity_number":13,"body":"lifecycle_restart_invalid","attributes":{"service.name":"setup","service.lang":"bash","code.filepath":"/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/.base/dist/script/docker/lib/compose_emit.sh","code.lineno":151,"thread.id":"108","display":"setup.toml:[lifecycle] restart is invalid (not one of no/always/unless-stopped/on-failure/on-failure:N), so the restart field is omitted (restart=)","restart":""}}
{"timestamp":"2026-12-08T11:14:40.164022Z","severity_text":"INFO","severity_number":9,"body":"config_components_provisioned","attributes":{"service.name":"setup","service.lang":"bash","code.filepath":"/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/.base/dist/script/docker/lib/deploy.sh","code.lineno":1018,"thread.id":"108","display":"[setup] config components provisioned (dev bind-mount / deploy bake): shell","count":"1"}}
{"timestamp":"2026-12-08T11:14:40.179683Z","severity_text":"WARN","severity_number":13,"body":"config_files_unprovisioned","attributes":{"service.name":"setup","service.lang":"bash","code.filepath":"/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/.base/dist/script/docker/lib/deploy.sh","code.lineno":1033,"thread.id":"108","display":"[setup] these files sit directly under /tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/config/ and are provisioned by NEITHER half of the config channel (it works per component directory): host.yaml.example. Move them under config/<component>/ to have them bind-mounted in development and baked at deploy.","count":"1"}}
{"timestamp":"2026-12-08T11:14:40.207650Z","severity_text":"INFO","severity_number":9,"body":"env_regenerated","attributes":{"service.name":"setup","service.lang":"bash","code.filepath":"/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/.base/dist/script/docker/lib/setup_cmd.sh","code.lineno":2516,"thread.id":"108","display":".env / .env.generated / compose.yaml updated"}}
[setup] USER=cyc (1000:1000)  GPU=false/off  GUI=false/off  IMAGE=mujoco-repo-b1be9b8e92df  WS=/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo
ERROR: failed to build: failed to update builder last activity time: open /home/cyc/.docker/buildx/activity/.tmp-rootless310996240: read-only file system
error: recipe `build` failed on line 84 with exit code 1
[exit 1]
```

</details>

<details>
<summary>README build retry</summary>

```text
$ env BUILDX_CONFIG=/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/../buildx just docker build -t stream
./script/build.sh "$@"
 Image cyc/mujoco-repo-b1be9b8e92df:stream Building 


























#27 exporting manifest list sha256:b221f2e03fb0a220944169cf94d9d02f17a7071160d93b8b09d7842445141008 0.0s done
#27 naming to docker.io/cyc/mujoco-repo-b1be9b8e92df:stream
#27 naming to docker.io/cyc/mujoco-repo-b1be9b8e92df:stream done

 Image cyc/mujoco-repo-b1be9b8e92df:stream Built 
[exit 0]
```

</details>

<details>
<summary>Detached startup and registry pull</summary>

```text
$ just docker run -t stream -d
./script/run.sh "$@"
 Container mujoco-repo-b1be9b8e92df-stream-1 Creating 
 Container mujoco-repo-b1be9b8e92df-stream-1 Created 
 Container mujoco-repo-b1be9b8e92df-stream-1 Starting 
 Container mujoco-repo-b1be9b8e92df-stream-1 Started 
0.1.0-rc1: Pulling from ycpss91255-lab/mujoco_web_viewer
dc8718f417b5: Pulling fs layer
6cf912a7a325: Pulling fs layer
f9db264c01c1: Pulling fs layer
bbe9f1fd0eaf: Pulling fs layer
4f4fb700ef54: Pulling fs layer
4765b6de3ce7: Pulling fs layer
ec5b8d44d064: Pulling fs layer
d510a536917a: Pulling fs layer
e8bea62678e5: Pulling fs layer
40ece89ac331: Pulling fs layer
b1dd3d113aab: Pulling fs layer
6eea7ad2630a: Pulling fs layer
c7862c65d490: Pulling fs layer
7dcc6c550151: Pulling fs layer
d2bc4de96021: Pulling fs layer
f9db264c01c1: Already exists
6cf912a7a325: Already exists
6eea7ad2630a: Already exists
4f4fb700ef54: Already exists
c7862c65d490: Already exists
b1dd3d113aab: Already exists
44136fa355b3: Already exists
dc8718f417b5: Download complete
e8bea62678e5: Download complete
d510a536917a: Download complete
4765b6de3ce7: Download complete
bbe9f1fd0eaf: Download complete
4f4fb700ef54: Pull complete
bbe9f1fd0eaf: Pull complete
40ece89ac331: Download complete
ec5b8d44d064: Download complete
7dcc6c550151: Download complete
d2bc4de96021: Download complete
87413fab0a3a: Download complete
ec5b8d44d064: Pull complete
e8bea62678e5: Pull complete
d510a536917a: Pull complete
4765b6de3ce7: Pull complete
40ece89ac331: Pull complete
7dcc6c550151: Pull complete
d2bc4de96021: Pull complete
dc8718f417b5: Pull complete
Digest: sha256:073d254f258aae986c7dc7b93b1a0e36af21e17b594200199e9f9e3f78641ec1
Status: Downloaded newer image for ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1
ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1
e07d6f23389448957f9cc9040974ed8ee6e672678430bbbb9ca0f79975303c9e
[exit 0]

$ docker ps -a --filter label=com.docker.compose.project=mujoco-repo-b1be9b8e92df --format \{\{.Names\}\}\ \{\{.Image\}\}\ \{\{.Status\}\}
cyc-mujoco-repo-b1be9b8e92df-mjv-mujoco-repo-b1be9b8e92df ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 Up Less than a second
mujoco-repo-b1be9b8e92df-stream-1 cyc/mujoco-repo-b1be9b8e92df:stream Up 6 seconds
[exit 0]

$ docker image ls ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 --digests
REPOSITORY                                 TAG         DIGEST                                                                    IMAGE ID       CREATED         SIZE
ghcr.io/ycpss91255-lab/mujoco_web_viewer   0.1.0-rc1   sha256:073d254f258aae986c7dc7b93b1a0e36af21e17b594200199e9f9e3f78641ec1   073d254f258a   2 minutes ago   354MB
[exit 0]
```

</details>

<details>
<summary>Pendulum workload</summary>

```text
$ just docker exec -t stream mj-up stream
./script/exec.sh "$@"
======== Running on http://0.0.0.0:50403 ========
(Press CTRL+C to quit)
[exit 0]
```

</details>

<details>
<summary>Browser dependencies</summary>

```text
$ python3 -m pip install --target ../python playwright numpy pillow imageio-ffmpeg
WARNING: The directory '/home/cyc/.cache/pip' or its parent directory is not owned or is not writable by the current user. The cache has been disabled. Check the permissions and owner of that directory. If executing pip with sudo, you should use sudo's -H flag.
Installing collected packages: pillow, numpy, imageio-ffmpeg, greenlet, playwright

Successfully installed greenlet-3.5.6 imageio-ffmpeg-0.8.2 numpy-2.5.5 pillow-13.0.0 playwright-1.65.3
[exit 0]
```

</details>

<details>
<summary>Pendulum browser attempt</summary>

```text
$ curl -fsS http://127.0.0.1:50403/healthz
ok[exit 0]

$ env PYTHONPATH=/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/../python:/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/script/ci PLAYWRIGHT_BROWSERS_PATH=/tmp/mujoco-r2-playwright python3 ../capture.py http://127.0.0.1:34599/ pendulum
playwright._impl._errors.TargetClosedError: BrowserType.launch: Target page, context or browser has been closed

[pid=54][err] /tmp/mujoco-r2-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell: error while loading shared libraries: libnspr4.so: cannot open shared object file: No such file or directory
  - [pid=54][err] /tmp/mujoco-r2-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell: error while loading shared libraries: libnspr4.so: cannot open shared object file: No such file or directory

[exit 1]
```

</details>

<details>
<summary>Pendulum browser retry</summary>

```text
$ env LD_LIBRARY_PATH=/tmp/mj-parity-libs/usr/lib/x86_64-linux-gnu PYTHONPATH=/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/../python:/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/script/ci PLAYWRIGHT_BROWSERS_PATH=/tmp/mujoco-r2-playwright python3 ../capture.py http://127.0.0.1:34599/ pendulum
Chromium reached scene-ready and displayed the canvas
Canvas change 1.59% across 2.39 seconds
Chromium reached scene-ready and displayed the canvas
[exit 0]
```

</details>

<details>
<summary>Video encoding and size</summary>

```text
$ ../python/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2 -hide_banner -loglevel error -y -sseof -10 -i ../video/demo.webm -an -t 10 -c:v libx264 -pix_fmt yuv420p -movflags +faststart ../demo.mp4
[exit 0]

$ ../python/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2 -hide_banner -i ../demo.mp4 -f null -
Input #0, mov,mp4,m4a,3gp,3g2,mj2, from '../demo.mp4':
  Metadata:
    major_brand     : isom
    minor_version   : 512
    compatible_brands: isomiso2avc1mp41
    encoder         : Lavf63.1.102
  Duration: 00:00:10.00, start: 0.000000, bitrate: 28 kb/s
  Stream #0:0[0x1](eng): Video: h264 (High) (avc1 / 0x31637661), yuv420p(progressive), 640x480 [SAR 1:1 DAR 4:3], 25 kb/s, 25 fps, 25 tbr, 12800 tbn (default)
    Metadata:
      handler_name    : VideoHandler
      encoder         : Lavc63.1.102 libx264
Stream mapping:
  Stream #0:0 -> #0:0 (h264 (native) -> wrapped_avframe (native))
Press [q] to stop, [?] for help
Output #0, null, to 'pipe:':
  Metadata:
    major_brand     : isom
    minor_version   : 512
    compatible_brands: isomiso2avc1mp41
    encoder         : Lavf63.1.102
  Stream #0:0(eng): Video: wrapped_avframe, yuv420p(progressive), 640x480 [SAR 1:1 DAR 4:3], q=2-31, 200 kb/s, 25 fps, 25 tbn (default)
    Metadata:
      encoder         : Lavc63.1.102 wrapped_avframe
      handler_name    : VideoHandler
[out#0/null @ 0x62e7e034e1c0] video:104KiB audio:0KiB subtitle:0KiB other streams:0KiB global headers:0KiB muxing overhead: unknown
frame=  250 fps=0.0 q=-0.0 Lsize=N/A time=00:00:10.00 bitrate=N/A speed= 197x elapsed=0:00:00.05    
[exit 0]

$ wc -c ../demo.mp4 doc/verification/evidence/rc1/pendulum-1.png doc/verification/evidence/rc1/pendulum-2.png
35882 ../demo.mp4
 8811 doc/verification/evidence/rc1/pendulum-1.png
 8565 doc/verification/evidence/rc1/pendulum-2.png
53258 total
[exit 0]
```

</details>

<details>
<summary>Pendulum stop and camera bot restart</summary>

```text
$ docker exec mujoco-repo-b1be9b8e92df-stream-1 kill -TERM 41
[exit 0]

$ just docker stop
./script/stop.sh "$@"
 Container mujoco-repo-b1be9b8e92df-stream-1 Stopping 
 Container mujoco-repo-b1be9b8e92df-stream-1 Stopped 
 Container mujoco-repo-b1be9b8e92df-stream-1 Removing 
 Container mujoco-repo-b1be9b8e92df-stream-1 Removed 
[reclaim] scoped reclaim: 17 labelled network(s); keeping 15 whose checkout still exists, 0 with a container attached, 0 inside the 6h grace window; left alone 0 that record no readable checkout path and 0 whose age could not be read.
[reclaim] scoped reclaim: 0 labelled build image(s); keeping 0 whose checkout still exists and 0 inside the grace window; left alone 0 that record no readable checkout path.
[reclaim] removing 2 orphaned network(s) whose checkout no longer exists.
[exit 0]

$ docker ps -a --filter label=com.docker.compose.project=mujoco-repo-b1be9b8e92df --format \{\{.Names\}\}\ \{\{.Status\}\}
[exit 0]

$ env MJ_VIEWER_IMAGE=ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 just docker run -t stream -d
./script/run.sh "$@"
 Container mujoco-repo-b1be9b8e92df-stream-1 Creating 
 Container mujoco-repo-b1be9b8e92df-stream-1 Created 
 Container mujoco-repo-b1be9b8e92df-stream-1 Starting 
 Container mujoco-repo-b1be9b8e92df-stream-1 Started 
f2e5c1ccd80f4ce375430382025ecfd79f0cacdfc6363d4de52be28741bb5b8c
[exit 0]

$ docker ps -a --filter label=com.docker.compose.project=mujoco-repo-b1be9b8e92df --format \{\{.Names\}\}\ \{\{.Image\}\}\ \{\{.Status\}\}
cyc-mujoco-repo-b1be9b8e92df-mjv-mujoco-repo-b1be9b8e92df ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc1 Up Less than a second
mujoco-repo-b1be9b8e92df-stream-1 cyc/mujoco-repo-b1be9b8e92df:stream Up 1 second
[exit 0]
```

</details>

<details>
<summary>Camera bot workload</summary>

```text
$ env MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
[exit 0]
```

</details>

<details>
<summary>Camera bot manifest and capture</summary>

```text
$ curl --retry 8 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:50403/model/manifest.json
{"protocol": "mjviz.v1", "mujoco_version": "3.12.0", "entry": "scene.xml", "files": ["scene.xml"], "model_sha256": "f1c3a0bbf52b439b9a993edcc5cdcd58b29b0dcc9f8b8e8354f9e26eb6a34a79"}[exit 0]

$ env LD_LIBRARY_PATH=/tmp/mj-parity-libs/usr/lib/x86_64-linux-gnu PYTHONPATH=/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/../python:/tmp/claude-1000/s/679669791909/scratchpad/codex/rc1-mujoco/repo/script/ci PLAYWRIGHT_BROWSERS_PATH=/tmp/mujoco-r2-playwright python3 ../capture.py http://127.0.0.1:34599/ camera
Chromium reached scene-ready and displayed the canvas
[exit 0]

$ wc -c doc/verification/evidence/rc1/camera-bot.png doc/verification/evidence/rc1/pendulum-1.png doc/verification/evidence/rc1/pendulum-2.png
 6344 doc/verification/evidence/rc1/camera-bot.png
 8811 doc/verification/evidence/rc1/pendulum-1.png
 8565 doc/verification/evidence/rc1/pendulum-2.png
23720 total
[exit 0]
```

</details>

<details>
<summary>Camera bot process identification</summary>

```text
$ docker top mujoco-repo-b1be9b8e92df-stream-1 -eo pid\,ppid\,args
PID                 PPID                COMMAND
268931              268905              /sbin/docker-init -- /usr/local/lib/base/entrypoint.sh sleep infinity
268950              268931              sleep infinity
270261              268905              /opt/mujoco-venv/bin/python -m mj_devkit.run_scene example/camera_bot.yaml
[exit 0]

$ docker exec mujoco-repo-b1be9b8e92df-stream-1 ps -eo pid\,args
    PID COMMAND
      1 /sbin/docker-init -- /usr/local/lib/base/entrypoint.sh sleep infinity
      7 sleep infinity
     41 /opt/mujoco-venv/bin/python -m mj_devkit.run_scene example/camera_bot.yaml
     56 ps -eo pid,args
[exit 0]
```

</details>

<details>
<summary>Final stop</summary>

```text
$ docker exec mujoco-repo-b1be9b8e92df-stream-1 kill -TERM 41
[exit 0]

$ just docker stop
./script/stop.sh "$@"
 Container mujoco-repo-b1be9b8e92df-stream-1 Stopping 
 Container mujoco-repo-b1be9b8e92df-stream-1 Stopped 
 Container mujoco-repo-b1be9b8e92df-stream-1 Removing 
 Container mujoco-repo-b1be9b8e92df-stream-1 Removed 
[reclaim] scoped reclaim: 15 labelled network(s); keeping 15 whose checkout still exists, 0 with a container attached, 0 inside the 6h grace window; left alone 0 that record no readable checkout path and 0 whose age could not be read.
[reclaim] scoped reclaim: 0 labelled build image(s); keeping 0 whose checkout still exists and 0 inside the grace window; left alone 0 that record no readable checkout path.
[exit 0]

$ docker ps -a --filter label=com.docker.compose.project=mujoco-repo-b1be9b8e92df --format \{\{.Names\}\}\ \{\{.Status\}\}
[exit 0]
```

</details>

<details>
<summary>Evidence integrity and ignored files</summary>

```text
$ ../python/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2 -hide_banner -loglevel error -i ../demo.mp4 -f framemd5 ../frames.md5
[exit 0]

$ awk \!/\^#/\ \{seen\[\$NF\]=1\;\ frames++\}\ END\ \{print\ frames\ \"\ frames\,\ \"\ length\(seen\)\ \"\ distinct\ decoded\ hashes\"\;\ exit\ \!\(frames\ ==\ 250\ \&\&\ length\(seen\)\>1\)\} ../frames.md5
250 frames, 235 distinct decoded hashes
[exit 0]

$ sha256sum ../demo.mp4 doc/verification/evidence/rc1/camera-bot.png doc/verification/evidence/rc1/pendulum-1.png doc/verification/evidence/rc1/pendulum-2.png
653e0bc44e3bd00b17108a140fba93265389156e773b4208e16b376e255e5438  ../demo.mp4
30ec7831d6cce81cfe39525072b316627eea8d8f208c97aeb92a7d31418a58ad  doc/verification/evidence/rc1/camera-bot.png
af40191a41a44cc7097a684afa21918096cef5e023f56e90404728aa8d85790f  doc/verification/evidence/rc1/pendulum-1.png
e6205d72e4bc794ffebb80fd296dcad1db605d541459cba1439f73bfac16aa24  doc/verification/evidence/rc1/pendulum-2.png
[exit 0]

$ git status --ignored --short
?? doc/verification/
!! .env
!! .env.generated
!! .env.local
!! compose.yaml
!! config/host.yaml
!! log/
!! script/ci/__pycache__/
!! setup.local.toml
[exit 0]
```

</details>
