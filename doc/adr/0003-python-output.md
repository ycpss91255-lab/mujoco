# Python output with optional ROS IO

Accepted. `MJ_OUTPUT_MODE` accepts `python`. Sensor readers and callbacks
run in the simulator, and rendering is deferred until a subscriber requests
a camera frame. `MJ_IO_PLUGIN=module:function` initializes optional IO
after model loading and before the workload starts. The reference plugin
uses ROS 2 Jazzy for clock, joints and the example camera and drive.
`MJ_ROS=1` remains a deprecated alias.
