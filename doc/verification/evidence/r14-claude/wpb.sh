#!/bin/bash
label=$1 gpu=$2
cd ~/verify-r14-claude
S=mujoco-mujoco-96c6d219a6fb-stream-1
docker exec -e GPU=$gpu -e SETTLE=4 claude-r14-mj-pw bash /w/rec.sh http://127.0.0.1:5174/ /w/out $label 18 > out/$label-rec.log 2>&1 &
rp=$!
until [ -f out/$label-ready ]; do sleep 0.05; done
sleep 4
t0=$(date +%s%3N)
docker exec $S bash -lc "source /opt/ros/jazzy/setup.bash; timeout 6 ros2 topic pub -r 20 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.72}}'" >/dev/null 2>&1
docker exec $S bash -lc "source /opt/ros/jazzy/setup.bash; ros2 topic pub -t 3 -r 20 /cmd_vel geometry_msgs/msg/Twist '{}'" >/dev/null 2>&1
t1=$(date +%s%3N)
echo "{\"pub_start_wall\": $t0, \"pub_end_wall\": $t1}" > out/$label-pub.json
wait $rp
cat out/$label-pub.json
