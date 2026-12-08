#!/bin/bash
set -u
url=$1 out=$2 label=$3 secs=$4
W=${W:-960} H=${H:-540}
command -v ffmpeg >/dev/null || { apt-get update -qq >/dev/null 2>&1; apt-get install -y -qq ffmpeg >/dev/null 2>&1; }
mkdir -p /tmp/p && cd /tmp/p && { [ -d node_modules/playwright ] || { npm init -y >/dev/null; npm i -s playwright@1.58.2 >/dev/null 2>&1; }; } && cp /w/probe.mjs .
pgrep Xvfb >/dev/null || { Xvfb :99 -screen 0 ${W}x${H}x24 >/dev/null 2>&1 & sleep 2; }
export DISPLAY=:99 W H
rm -f "$out/$label-ready"
node probe.mjs "$url" "$out" "$secs" "$label" > "$out/$label-node.log" 2>&1 &
npid=$!
until [ -f "$out/$label-ready" ]; do sleep 0.05; done
ffmpeg -y -loglevel error -f x11grab -framerate 60 -video_size ${W}x${H} -i :99 -t $secs -c:v libx264 -preset ultrafast -qp 0 -pix_fmt yuv444p -r 60 "$out/$label-lossless.mkv"
wait $npid
ffmpeg -y -loglevel error -i "$out/$label-lossless.mkv" -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -r 60 "$out/$label.mp4"
cat "$out/$label-node.log"
