# Warehouse live render rate on rc3

[Issue #114](https://github.com/ycpss91255-lab/mujoco/issues/114) follows up on the [live measurement in PR #91](https://github.com/ycpss91255-lab/mujoco/pull/91). This measures offscreen RGB readback against wall time. It excludes display, video encoding and ROS delivery.

## RGB capture round

**Reduced settings reached the 600-frame cap in all six runs** (59.998–59.999 distinct fps). Defaults delivered 43.492–54.157 fps at 640×480 and 48.228–57.253 fps at 320×240. Every run had gaps longer than 16.67 ms. The longest gaps were 75.680 ms with defaults and 42.890 ms with the reduced preset.

cr-server-002 ran the benchmark tests, all captures, Matplotlib plots, FFmpeg encoding and verification. EGL reported `llvmpipe (LLVM 20.1.2, 256 bits)` on CPU with no GPU passed through. One continuous `flock` covered all measurements. Load is the one-minute average from `/proc/loadavg` before and after each container.

| Resolution | Settings | Run | Distinct frames | Wall s | Distinct fps | Max gap ms | Load before → after |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 640×480 | default | 1 | 435 | 10.001815143 | 43.492 | 73.447 | 1.91 → 4.48 |
| 640×480 | default | 2 | 511 | 10.007444298 | 51.062 | 56.923 | 4.48 → 7.09 |
| 640×480 | default | 3 | 542 | 10.007970137 | 54.157 | 54.877 | 7.09 → 7.41 |
| 640×480 | reduced | 1 | 600 | 10.000144198 | 59.999 | 37.503 | 7.41 → 6.42 |
| 640×480 | reduced | 2 | 600 | 10.000245623 | 59.999 | 36.716 | 6.42 → 8.07 |
| 640×480 | reduced | 3 | 600 | 10.000175176 | 59.999 | 42.890 | 8.07 → 6.63 |
| 320×240 | default | 1 | 521 | 10.014077800 | 52.027 | 67.310 | 6.63 → 8.25 |
| 320×240 | default | 2 | 573 | 10.008240042 | 57.253 | 65.492 | 8.25 → 9.89 |
| 320×240 | default | 3 | 483 | 10.014846061 | 48.228 | 75.680 | 9.89 → 7.86 |
| 320×240 | reduced | 1 | 600 | 10.000361780 | 59.998 | 36.908 | 7.86 → 6.65 |
| 320×240 | reduced | 2 | 600 | 10.000243544 | 59.999 | 41.117 | 6.65 → 5.63 |
| 320×240 | reduced | 3 | 600 | 10.000144529 | 59.999 | 40.337 | 5.63 → 6.07 |

All 6,665 frames matched the [CSV timestamps and RGB SHA-256 hashes](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/5217a4d6f73f82e03b10977097a866eec8b966b0/doc/verification/evidence/live_render.csv) in capture order. Every hash was unique within its run. Recomputing the rates and gaps reproduced all twelve rows.

This round supersedes the first, which saved only hashes and timestamps. Its default ranges were 44.396–51.666 fps at 640×480 and 42.391–55.793 at 320×240. Reduced runs reached 59.998–59.999 fps. Maximum gaps were 70.446 and 38.635 ms respectively for default and reduced.

## Real-time video and frame verification

Each pair comes from **run 2**. Open a preview on GitHub for browser playback or download the lossless original for RGB verification. The previews use H.264 High with fast start. The originals use H.264 High 4:4:4 Predictive.

| Browser preview | pix_fmt | avg_frame_rate | Start s | Duration s | nb_read_frames | mpdecimate retained | CSV distinct |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [640 default](https://github.com/ycpss91255-lab/mujoco/blob/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_640-default-2-preview.mp4) | yuv420p | 511000000/10008049 | 0.015532 | 10.008049 | 511 | 511 | 511 |
| [640 reduced](https://github.com/ycpss91255-lab/mujoco/blob/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_640-reduced-2-preview.mp4) | yuv420p | 200000000/3334767 | 0.002911 | 10.004301 | 600 | 600 | 600 |
| [320 default](https://github.com/ycpss91255-lab/mujoco/blob/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_320-default-2-preview.mp4) | yuv420p | 191000000/3335311 | 0.018766 | 10.005933 | 573 | 573 | 573 |
| [320 reduced](https://github.com/ycpss91255-lab/mujoco/blob/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_320-reduced-2-preview.mp4) | yuv420p | 300000000/5002819 | 0.001086 | 10.005638 | 600 | 600 | 600 |

| Lossless download | pix_fmt | avg_frame_rate | Start s | Duration s | nb_read_frames | mpdecimate retained | RGB matches / distinct |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [640 default](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_640-default-2.mp4) | gbrp | 511000000/10008049 | 0.015532 | 10.008049 | 511 | 511 | 511/511 |
| [640 reduced](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_640-reduced-2.mp4) | gbrp | 200000000/3334767 | 0.002911 | 10.004301 | 600 | 600 | 600/600 |
| [320 default](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_320-default-2.mp4) | gbrp | 191000000/3335311 | 0.018766 | 10.005933 | 573 | 573 | 573/573 |
| [320 reduced](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/ff2d8f5b3109e9830a368a18a1852ce055d8fa47/doc/verification/evidence/live_render_320-reduced-2.mp4) | gbrp | 300000000/5002819 | 0.001086 | 10.005638 | 600 | 600 | 600/600 |

The benchmark targets 60 Hz. Playback uses variable frame rate to preserve every completion, including catch-up frames. Each packet PTS equals `wall_done_s` rounded to the nearest microsecond, including the initial delay. All 2,284 timestamps were within 0.5 µs. The last frame has a nominal 1/60 s duration. FFprobe reports stream duration from the first PTS through that final hold, so its average differs from the wall-clock rate above.

FFprobe counted decoded frames. FFmpeg applied `mpdecimate=hi=0:lo=0:frac=0` with passthrough timing. The retained counts equal the measured distinct counts. All 2,284 preview timestamps matched their lossless counterparts exactly. The SHA-256 hash of each lossless RGB24 frame matched its CSV row in order.

## Charts

Each line follows one run. The first chart counts first appearances of RGB hashes in the preceding second, sampled at 60 Hz. It excludes the left endpoint and includes the right. Catch-up after a stall can put more than 60 completions in a sliding window.

![Distinct fps over wall time for all twelve runs](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/5217a4d6f73f82e03b10977097a866eec8b966b0/doc/verification/evidence/live_render_fps.png)

The second chart shows the percentage of intervals at or below each gap length. Dashed lines mark 60 fps and 16.67 ms respectively.

![Cumulative distribution of gaps between distinct frames](https://raw.githubusercontent.com/ycpss91255-lab/mujoco/5217a4d6f73f82e03b10977097a866eec8b966b0/doc/verification/evidence/live_render_gaps.png)

## Method

[The benchmark](../../test/live_render.py) uses the image's `example/warehouse_pushback.yaml`, framework and Python environment. It follows [the earlier capture](https://gist.github.com/ycpss91255/f31b23cdd6ac65f0a0026434d4ecce99) with both wheel drives at 3.0 and the same camera. Default preserves the model's quality and renderer flags. Reduced reproduces the gist's full preset, disabling shadows, reflections and skybox and setting offsamples to 0, numslices to 12 and numstacks to 8.

Each fresh process warms up with 20 renders. Frame i targets i/60 seconds. This limits the full run to 600 frames. Reaching the cap does not measure available headroom. When late, the loop advances physics to current wall time, always advancing at least one step. It can catch up after a stall. It stops starting frames at 10 seconds and counts any final overrun in elapsed time. RGB completion is timed after readback and before hashing. Hashing runs inside the loop. By default only timestamps and hashes are retained. With `--output`, the loop also keeps the RGB bytes in memory. It writes packed RGB24 to `frames.rgb` and one timestamp and SHA-256 per frame to `frames.csv` after timing ends.

Distinct fps equals the number of unique RGB hashes divided by elapsed wall seconds. The gap is the longest interval between successive first appearances of hashes, excluding startup and shutdown. An average near 60 can include individual intervals longer than 16.67 ms.

## Reproduce

Run the blocks in order in one Bash session from the checkout on cr-server-002 with rootless Docker. Container UID 0 maps to the invoking user. The lock covers all twelve timed containers. The pinned rc3 image was already cached.

```bash
python3 -B -m unittest discover -s test -p test_live_render.py
set -euo pipefail
job=mujoco-114
image=ghcr.io/ycpss91255-lab/mujoco:v0.1.0-rc3@sha256:ec8de0a79c4d8b234c8c8f33181a4a381e7a6cc3ad7d5d4b1f41989f2e6c56a1
docker image inspect "$image" >/dev/null || docker pull "$image"
mkdir captures
exec 9>~/gazebo_ws_jobs/perf.lock
flock 9
for width in 640 320; do
  for settings in default reduced; do
    for run in 1 2 3; do
      id=$width-$settings-$run
      echo "$id"
      cat /proc/loadavg | tee captures/$id.before
      docker run --rm -i --label ws=gazebo_ws --label owner="$job" \
        -u 0:0 -v "$PWD/captures:/captures" \
        -e MUJOCO_GL=egl -e LIBGL_ALWAYS_SOFTWARE=1 -e GALLIUM_DRIVER=llvmpipe \
        "$image" /opt/mujoco-venv/bin/python - "$width" "$settings" \
        --output "/captures/$id" < test/live_render.py > captures/$id.log
      cat /proc/loadavg | tee captures/$id.after
      grep -E '^(renderer|frames)' captures/$id.log
    done
  done
done
flock -u 9
```

For each `captures/<width>-<settings>-<run>/frames.csv`, prepend the three directory fields and a zero-based frame number. Verify each digest against the corresponding block of width × height × 3 bytes in `frames.rgb`. Check the distinct count, elapsed-time rate and maximum gap against the run log. Regenerate both charts from the merged CSV with Matplotlib.

```bash
evidence=doc/verification/evidence
{
  echo width,settings,run,frame,wall_done_s,rgb_sha256
  for width in 640 320; do
    for settings in default reduced; do
      for run in 1 2 3; do
        awk -v key="$width,$settings,$run" 'NR>1 {print key "," NR-2 "," $0}' \
          "captures/$width-$settings-$run/frames.csv"
      done
    done
  done
} > "$evidence/live_render.csv"
docker run --rm --label ws=gazebo_ws --label owner="$job" -u 0:0 \
  -e MPLCONFIGDIR=/tmp/mpl -e MPLBACKEND=Agg -v "$PWD:/work" -w /work \
  --entrypoint python quay.io/jupyter/scipy-notebook@sha256:c5cdf01d7c38c4b9aa4dc3e54055eaba348eacecbfb24115b3cdf981e45364ef -B test/plot_live_render.py
```

Encode and check the four recordings after capture. The filter selects a timestamp by frame index. The comparisons use each run’s original CSV, whose rows are also in the merged log.

```bash
cd captures
media=linuxserver/ffmpeg@sha256:03edd818f750c2b144872eac9de11396efec9502fecebe4ad3491c84382dd07d
job=mujoco-114
container=(docker run --rm --label ws=gazebo_ws --label owner="$job" -u 0:0 -v "$PWD:/data" -w /data)
for id in 640-default-2 640-reduced-2 320-default-2 320-reduced-2; do
  w=${id%%-*}
  out=live_render_$id.mp4
  pts=$(python3 - "$id/frames.csv" <<'PY'
import csv, sys
times = [str(round(float(row["wall_done_s"]) * 1000000)) for row in csv.DictReader(open(sys.argv[1]))]
def expr(a, b):
    if b == a + 1:
        return times[a]
    mid = (a + b) // 2
    return f"if(lt(N,{mid}),{expr(a,mid)},{expr(mid,b)})"
print(expr(0, len(times)))
PY
)
  "${container[@]}" "$media" -v error -f rawvideo -pixel_format rgb24 -video_size "${w}x$((w*3/4))" -framerate 60 -i "$id/frames.rgb" \
    -vf "settb=1/1000000,setpts='$pts'" -fps_mode passthrough -enc_time_base 1:1000000 \
    -c:v libx264rgb -crf 0 -preset slow -movie_timescale 1000000 -video_track_timescale 1000000 -movflags +faststart -y "$out"
  "${container[@]}" --entrypoint ffprobe "$media" -v error -count_frames \
    -show_entries stream=avg_frame_rate,nb_read_frames,duration,start_time:packet=pts_time -of json "$out" > "$id.probe"
  "${container[@]}" "$media" -v error -i "$out" \
    -vf mpdecimate=hi=0:lo=0:frac=0 -fps_mode passthrough -pix_fmt rgb24 -f framehash -hash sha256 - > "$id.hash"
  python3 - "$id" "$out" <<'PY'
import csv, sys, json, os
from decimal import Decimal
id = sys.argv[1]
rows = list(csv.DictReader(open(id + "/frames.csv")))
probe = json.load(open(id + ".probe"))
hashes = [line.strip().split()[-1] for line in open(id + ".hash") if not line.startswith("#")]
print(id, os.path.getsize(sys.argv[2]), probe["streams"], len(rows), len(hashes))
assert len(rows) == int(probe["streams"][0]["nb_read_frames"]) == len(set(hashes))
assert hashes == [r["rgb_sha256"] for r in rows]
assert len(probe["packets"]) == len(rows)
for packet, row in zip(probe["packets"], rows):
    assert abs(Decimal(packet["pts_time"]) - Decimal(row["wall_done_s"])) <= Decimal("0.0000005")
PY
done
```

### Browser preview verification

On cr-server-002, the locked preview encode and verification ran at a one-minute load of 2.02 → 2.33. From the repository root, using the same pinned FFmpeg image as the lossless encode, run

```bash
media=linuxserver/ffmpeg@sha256:03edd818f750c2b144872eac9de11396efec9502fecebe4ad3491c84382dd07d
job=mujoco-114
exec 9>~/gazebo_ws_jobs/perf.lock
flock 9
cat /proc/loadavg
trap 'cat /proc/loadavg' EXIT
cd doc/verification/evidence
container=(docker run --rm --label ws=gazebo_ws --label owner="$job" -u 0:0 -v "$PWD:/data" -w /data)
for src in live_render_*-2.mp4; do
  out=${src%.mp4}-preview.mp4
  "${container[@]}" "$media" -v error -copyts -i "$src" -fps_mode passthrough \
    -enc_time_base 1:1000000 -c:v libx264 -profile:v high -pix_fmt yuv420p -bf 0 -crf 10 \
    -movie_timescale 1000000 -video_track_timescale 1000000 -movflags +faststart -y "$out"
  for f in "$src" "$out"; do
    "${container[@]}" --entrypoint ffprobe "$media" -v error -count_frames \
      -show_entries stream=profile,pix_fmt,time_base,avg_frame_rate,nb_read_frames,duration,start_time:packet=pts -of json "$f" > "$f.json"
    "${container[@]}" "$media" -v error -i "$f" -vf mpdecimate=hi=0:lo=0:frac=0 \
      -fps_mode passthrough -pix_fmt rgb24 -f framehash -hash sha256 - > "$f.hash"
  done
done
```

Compare each packet PTS in microseconds with the rounded CSV completion time in frame order. Count the data rows in each framehash file after filtering. Only the lossless files reproduce the CSV RGB hashes.
