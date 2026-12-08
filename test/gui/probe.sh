#!/usr/bin/env bash
set -euo pipefail
output="${1:-/tmp/gui-evidence}"
mkdir "$output"
cd "$output"

xdpyinfo -queryExtensions > x11.txt
if ! grep -E '^[[:space:]]+GLX([[:space:]]|$)' x11.txt; then
  printf 'The X server does not advertise GLX\n' >&2
  exit 1
fi
glxinfo -B | tee glx.txt
if ! grep -E '^OpenGL version string: .+' glx.txt; then
  printf 'GLX did not report an OpenGL version string\n' >&2
  exit 1
fi

runtime_dir="$(mktemp -d)"
XDG_RUNTIME_DIR="$runtime_dir" mj-up gui > simulator.log 2>&1 &
viewer=$!
cleanup() {
  kill -KILL "$viewer" 2>/dev/null || true
  wait "$viewer" 2>/dev/null || true
  rmdir "$runtime_dir" 2>/dev/null || true
  cat simulator.log
}
trap cleanup EXIT

window=
for ((attempt = 0; attempt < 120; attempt++)); do
  kill -0 "$viewer"
  if windows="$(xdotool search --onlyvisible --name '^MuJoCo')"; then
    window="${windows%%$'\n'*}"
    break
  fi
  sleep 0.25
done
if [[ -z "$window" ]]; then
  xwininfo -root -tree >&2
  printf 'The MuJoCo window did not become visible\n' >&2
  exit 1
fi
xwininfo -id "$window" | tee window.txt
grep -F 'Map State: IsViewable' window.txt
sleep 1

ffmpeg -nostdin -v error -f x11grab -draw_mouse 0 -framerate 60 -window_id "$window" -i "$DISPLAY" \
  -filter_complex '[0:v]trim=end_frame=180,split=3[display][source][motion];
    [display]pad=ceil(iw/2)*2:ceil(ih/2)*2[video];
    [motion]mpdecimate=hi=0:lo=0:frac=0[changed]' \
  -map '[video]' -enc_time_base 1:1000000 -fps_mode passthrough \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p -movflags +faststart gui.mp4 \
  -map '[source]' -enc_time_base 1:1000000 -fps_mode passthrough -c:v rawvideo -f framehash source.sha256 \
  -map '[changed]' -enc_time_base 1:1000000 -fps_mode passthrough -f framehash decimated.sha256
kill -0 "$viewer"

ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_read_frames,duration \
  -of default=noprint_wrappers=1 gui.mp4 | tee ffprobe.txt
grep -Fx 'nb_read_frames=180' ffprobe.txt

awk -F ', *' -v min_sampling=45 -v min_motion=10 '
  /^#/ { next }
  FILENAME == ARGV[1] {
    if (frames == 0) first = $3
    last = $3
    frames++
    hashes[$NF] = 1
    next
  }
  { decimated++ }
  END {
    distinct = length(hashes)
    printf "Source frames: %d\nDistinct source SHA-256 hashes: %d\n", frames, distinct
    printf "Source frames after mpdecimate hi=0:lo=0:frac=0: %d\n", decimated
    if (frames != 180 || last <= first) {
      print "Expected 180 source frames spanning a positive duration" > "/dev/stderr"
      exit 1
    }
    sampling_rate = 1000000 * (frames - 1) / (last - first)
    distinct_rate = sampling_rate * distinct / frames
    decimated_rate = sampling_rate * decimated / frames
    printf "Measured source sampling: %.2f fps\n", sampling_rate
    printf "Measured distinct source frames: %.2f fps\n", distinct_rate
    printf "Measured decimated source frames: %.2f fps\n", decimated_rate
    if (sampling_rate < min_sampling) {
      printf "Source sampling below %d fps\n", min_sampling > "/dev/stderr"
      exit 1
    }
    if (distinct_rate < min_motion) {
      printf "Distinct source frames below %d fps\n", min_motion > "/dev/stderr"
      exit 1
    }
    if (decimated_rate < min_motion) {
      printf "Decimated source frames below %d fps\n", min_motion > "/dev/stderr"
      exit 1
    }
  }' source.sha256 decimated.sha256 | tee motion.txt
