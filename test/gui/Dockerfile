ARG GUI_IMAGE=mujoco-48:gui
FROM ${GUI_IMAGE}
USER 0
RUN /usr/local/libexec/base/apt-retry.sh 4 15 -- apt-get install -y --no-install-recommends \
        ffmpeg mesa-utils x11-utils xauth xdotool xvfb \
    && rm -rf /var/lib/apt/lists/*
ARG RUN_USER=user
USER ${RUN_USER}
