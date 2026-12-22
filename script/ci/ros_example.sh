#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work="$(mktemp -d)"
name="mujoco-ros-${work##*.}"
image="${ROS_STREAM_IMAGE:-mujoco-ros:${name,,}}"
owner="${CONTAINER_OWNER:-mujoco-44}"
cleanup() {
  if [[ "$?" != 0 ]]; then cat "$work"/*.log 2>/dev/null || true; fi
  docker rm -f "$name-app" "$name-sim" "$name-default" >/dev/null 2>&1 || true
  if [[ -z "${ROS_STREAM_IMAGE:-}" ]]; then docker image rm "$image" >/dev/null 2>&1 || true; fi
  rm -rf -- "$work"
}
trap cleanup EXIT
if [[ -z "${ROS_STREAM_IMAGE:-}" ]]; then
  docker build --label "owner=$owner" --build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)" \
    --build-arg TEST_TOOLS_IMAGE=test-tools:v0.43.0-rc9 --target stream-ros-legacy --tag "$image" .
fi
port="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
image_env="$(docker image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$image")"
grep -Fx 'ROS_DOMAIN_ID=37' <<<"$image_env"
grep -Fx 'ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST' <<<"$image_env"
docker run -d --init --name "$name-default" --label "owner=$owner" --network host \
  -e "MJ_WS_PORT=$port" -e MJ_IO_PLUGIN=mjviz.ros:setup_ros "$image" \
  mj-up scene /opt/mujoco/example/warehouse_pushback.yaml
base="http://127.0.0.1:$port"
wait_for_scene() {
  for ((attempt=0; attempt<80; attempt++)); do
    if curl -fsS "$base/healthz" >/dev/null 2>&1; then return; fi
    if [[ "$(docker inspect --format '{{.State.Running}}' "$1")" != true ]]; then break; fi
    sleep .25
  done
  curl -fsS "$base/healthz"
}
list_topics() {
  docker run --rm --label "owner=$owner" --network "$1" \
    -e "ROS_DOMAIN_ID=$2" -e "ROS_AUTOMATIC_DISCOVERY_RANGE=$3" \
    ros:jazzy ros2 topic list --no-daemon --spin-time 5
}
wait_for_scene "$name-default" || { docker logs "$name-default"; exit 1; }
list_topics host 37 LOCALHOST | tee "$work/default-local.log"
grep -Fx /clock "$work/default-local.log"
grep -Fx /cmd_vel "$work/default-local.log"
list_topics host 0 LOCALHOST | tee "$work/default-domain-zero.log"
list_topics bridge 37 SUBNET | tee "$work/default-subnet.log"
if grep -xE '/(clock|cmd_vel)' "$work/default-domain-zero.log" "$work/default-subnet.log"; then
  exit 1
fi
docker rm -f "$name-default" >/dev/null
export ROS_DOMAIN_ID
ROS_DOMAIN_ID="$(python3 -c 'import secrets; print(secrets.randbelow(100)+1)')"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
docker run -d --init --name "$name-app" --label "owner=$owner" --network host --ipc host \
  -e ROS_DOMAIN_ID -e ROS_AUTOMATIC_DISCOVERY_RANGE -v "$PWD/example/ros2/src:/ws/src:ro" \
  -w /ws ros:jazzy sleep infinity
docker exec "$name-app" bash -ec '
  source /opt/ros/jazzy/setup.bash
  colcon build --event-handlers console_direct+
  colcon test --event-handlers console_direct+
  colcon test-result --verbose
' >"$work/colcon.log" 2>&1
tail -5 "$work/colcon.log"
docker run -d --init --name "$name-sim" --label "owner=$owner" --network host --ipc host \
  -e ROS_DOMAIN_ID -e ROS_AUTOMATIC_DISCOVERY_RANGE -e "MJ_WS_PORT=$port" \
  -e MJ_ROS=1 "$image"
# Keep the live DDS participants in one container. The packages above
# still build and run their test suites inside the official Jazzy image.
docker cp "$name-app:/ws/install" "$work/install"
docker cp "$work/install" "$name-sim:/tmp/ros-example"
docker exec "$name-sim" mj-up headless --steps 2000 >"$work/alias.log" 2>&1 &
alias_sim=$!
docker exec -i "$name-sim" /usr/local/lib/base/entrypoint.sh \
  /opt/mujoco-venv/bin/python - < script/ci/ros_probe.py
wait "$alias_sim"
docker exec -e MJ_ROS=0 -e MJ_IO_PLUGIN=mjviz.ros:setup_ros "$name-sim" mj-up scene /opt/mujoco/example/camera_bot.yaml >"$work/sim.log" 2>&1 &
sim=$!
base="http://127.0.0.1:$port"
for ((attempt=0; attempt<80; attempt++)); do
  if curl -fsS "$base/healthz" >/dev/null 2>&1; then break; fi
  kill -0 "$sim"
  sleep .25
done
curl -fsS "$base/healthz"
docker exec "$name-sim" bash -ec '
  source /opt/ros/jazzy/setup.bash
  timeout 15 ros2 topic echo /joint_states sensor_msgs/msg/JointState --once --no-daemon
' >"$work/joints.log"
grep -F robot_left_wheel_joint "$work/joints.log"
docker exec "$name-sim" bash -ec '
  source /opt/ros/jazzy/setup.bash
  source /tmp/ros-example/setup.bash
  timeout --signal=INT 12 ros2 run example_app_py camera_subscriber
' >"$work/camera.log" 2>&1 &
subscriber=$!
docker exec -i "$name-sim" /opt/mujoco-venv/bin/python - "$base" <script/ci/ros_motion_probe.py >"$work/motion.log" 2>&1 &
probe=$!
docker exec "$name-sim" bash -ec '
  source /opt/ros/jazzy/setup.bash
  timeout 12 ros2 topic pub --wait-matching-subscriptions 1 --times 20 --rate 10 \
    /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"
' >"$work/cmd.log" 2>&1
wait "$probe"
wait "$subscriber" || [[ "$?" == 124 ]]
cat "$work/motion.log"
grep -m1 -F '640x480 encoding=rgb8' "$work/camera.log"
