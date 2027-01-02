#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source script/ci/docker_opts.sh
work="$(mktemp -d)"
name="mujoco-ros-${work##*.}"
image="${ROS_STREAM_IMAGE:-ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46}"
owner="${CONTAINER_OWNER:-mujoco-90}"
cleanup() {
  if [[ "$?" != 0 ]]; then cat "$work"/*.log 2>/dev/null || true; fi
  docker rm -f "$name-app" "$name-sim" "$name-default" >/dev/null 2>&1 || true
  rm -rf -- "$work"
}
trap cleanup EXIT
port="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
docker run -d --init --name "$name-default" --label "owner=$owner" "${docker_labels[@]}" --network host \
  -e "MJ_WS_PORT=$port" -e MJ_IO_PLUGIN=mujoco_ros_io:setup "$image" \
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
profile=/etc/mujoco_ros_io/fastdds-localhost.xml
local_client=(-v "$work/fastdds.xml:$profile:ro" -e "FASTRTPS_DEFAULT_PROFILES_FILE=$profile" -e ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT)
list_topics() {
  local network="$1" domain="$2"
  shift 2
  docker run --rm --label "owner=$owner" "${docker_labels[@]}" --network "$network" \
    -e "ROS_DOMAIN_ID=$domain" "$@" \
    ros:jazzy ros2 topic list --no-daemon --spin-time 5
}
wait_for_scene "$name-default" || { docker logs "$name-default"; exit 1; }
docker cp "$name-default:$profile" "$work/fastdds.xml"
docker logs "$name-default" >"$work/discovery.log" 2>&1
grep -Fx "ros_io discovery: range=LOCALHOST domain=0 profile=$profile" "$work/discovery.log"
docker exec "$name-default" /usr/local/lib/base/entrypoint.sh printenv ROS_DOMAIN_ID ROS_AUTOMATIC_DISCOVERY_RANGE FASTRTPS_DEFAULT_PROFILES_FILE >"$work/default.log"
grep -Fx 0 "$work/default.log"
grep -Fx SYSTEM_DEFAULT "$work/default.log"
grep -Fx "$profile" "$work/default.log"
list_topics host 0 "${local_client[@]}" | tee "$work/default-local.log"
grep -Fx /clock "$work/default-local.log"
grep -Fx /cmd_vel "$work/default-local.log"
list_topics host 1 "${local_client[@]}" | tee "$work/other-domain.log"
list_topics bridge 0 -e ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET | tee "$work/default-subnet.log"
if grep -xE '/(clock|cmd_vel)' "$work/other-domain.log" "$work/default-subnet.log"; then
  exit 1
fi
docker run --rm --label "owner=$owner" "${docker_labels[@]}" --network host \
  --user 1000:1000 -e HOME=/tmp -e ROS_DOMAIN_ID=0 "${local_client[@]}" \
  ros:jazzy bash -ec '
    timeout 20 ros2 topic echo --once --no-daemon --no-arr /robot_camera_depth/image_raw sensor_msgs/msg/Image \
      --filter "m.width == 640 and m.height == 480 and m.encoding == \"32FC1\" and len(m.data) == 1228800"
    timeout 20 ros2 topic echo --once --no-daemon /robot_chassis/scan sensor_msgs/msg/LaserScan \
      --filter "len(m.ranges) == 3"
    timeout 20 ros2 topic echo --once --no-daemon /robot_imu/data sensor_msgs/msg/Imu \
      --filter "m.orientation_covariance[0] == -1"
  '
docker rm -f "$name-default" >/dev/null
export ROS_DOMAIN_ID
ROS_DOMAIN_ID="$(python3 -c 'import secrets; print(secrets.randbelow(100)+1)')"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
docker run -d --init --name "$name-app" --label "owner=$owner" "${docker_labels[@]}" --network host \
  -e ROS_DOMAIN_ID "${local_client[@]}" -v "$PWD/example/ros2/src:/ws/src:ro" \
  -w /ws ros:jazzy sleep infinity
docker exec "$name-app" bash -ec '
  source /opt/ros/jazzy/setup.bash
  colcon build --event-handlers console_direct+
  colcon test --event-handlers console_direct+
  colcon test-result --verbose
' >"$work/colcon.log" 2>&1
tail -5 "$work/colcon.log"
docker run -d --init --name "$name-sim" --label "owner=$owner" "${docker_labels[@]}" --network host \
  -e ROS_DOMAIN_ID -e ROS_AUTOMATIC_DISCOVERY_RANGE -e "MJ_WS_PORT=$port" \
  -e MJ_IO_PLUGIN=mujoco_ros_io:setup "$image" sleep infinity
docker exec "$name-sim" /usr/local/lib/base/entrypoint.sh mj-up headless --steps 2000 >"$work/headless.log" 2>&1 &
headless_sim=$!
docker exec -i --user 1000:1000 -e HOME=/tmp "$name-app" /ros_entrypoint.sh python3 - < script/ci/ros_probe.py
wait "$headless_sim"
docker exec "$name-sim" /usr/local/lib/base/entrypoint.sh mj-up scene /opt/mujoco/example/camera_bot.yaml >"$work/sim.log" 2>&1 &
sim=$!
base="http://127.0.0.1:$port"
for ((attempt=0; attempt<80; attempt++)); do
  if curl -fsS "$base/healthz" >/dev/null 2>&1; then break; fi
  kill -0 "$sim"
  sleep .25
done
curl -fsS "$base/healthz"
docker exec --user 1000:1000 -e HOME=/tmp "$name-app" bash -ec '
  source /opt/ros/jazzy/setup.bash
  timeout 15 ros2 topic echo /joint_states sensor_msgs/msg/JointState --once --no-daemon
' >"$work/joints.log"
grep -F robot_left_wheel_joint "$work/joints.log"
docker exec -i "$name-sim" /opt/mujoco-venv/bin/python - "$base" <script/ci/ros_motion_probe.py >"$work/motion.log" 2>&1 &
probe=$!
docker exec --user 1000:1000 -e HOME=/tmp "$name-app" bash -ec '
  source /opt/ros/jazzy/setup.bash
  timeout 12 ros2 topic pub --wait-matching-subscriptions 1 --times 20 --rate 10 \
    /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"
' >"$work/cmd.log" 2>&1
wait "$probe"
cat "$work/motion.log"
docker exec --user 1000:1000 -e HOME=/tmp "$name-app" bash -ec '
  source /opt/ros/jazzy/setup.bash
  source install/setup.bash
  timeout -s INT -k 3 10 ros2 run example_app_py camera_subscriber || test "$?" = 124
' >"$work/camera.log" 2>&1
grep -m1 -E '\[FRAME OK\].*640x480 encoding=rgb8 frame_id=robot_camera_color$' "$work/camera.log"
