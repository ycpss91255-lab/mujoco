def joint_state(model, data, *, efforts=False):
    import mujoco

    names, positions, velocities, forces = [], [], [], []
    for index, kind in enumerate(model.jnt_type):
        if kind in (int(mujoco.mjtJoint.mjJNT_HINGE), int(mujoco.mjtJoint.mjJNT_SLIDE)):
            names.append(model.joint(index).name or f"joint_{index}")
            positions.append(float(data.qpos[model.jnt_qposadr[index]]))
            velocities.append(float(data.qvel[model.jnt_dofadr[index]]))
            forces.append(float(data.qfrc_actuator[model.jnt_dofadr[index]]))
    if efforts:
        return names, positions, velocities, forces
    return names, positions, velocities
