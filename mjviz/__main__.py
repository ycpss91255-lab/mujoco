import argparse
import asyncio
import logging
import os
import signal
import time

import mujoco
from aiohttp import web

from . import Config, Simulation, create_app


def main():
    parser = argparse.ArgumentParser(prog="mj-up")
    parser.add_argument("mode", choices=("gui", "headless", "stream"))
    parser.add_argument("--steps", type=int, help="stop headless mode after this many steps")
    args = parser.parse_args()
    if args.steps is not None and (args.mode != "headless" or args.steps <= 0):
        parser.error("--steps requires headless mode and a positive count")
    try:
        config = Config.from_env()
        if args.mode == "gui":
            os.execlp("simulate", "simulate", str(config.entry))
        sim = Simulation(config)
        if args.mode == "headless":
            deadline = time.monotonic()
            steps = 0
            while args.steps is None or steps < args.steps:
                mujoco.mj_step(sim.model, sim.data)
                steps += 1
                deadline = max(deadline + sim.model.opt.timestep, time.monotonic())
                time.sleep(max(0, deadline - time.monotonic()))
            return
    except (OSError, ValueError, mujoco.FatalError) as error:
        parser.exit(2, f"mj-up: {error}\n")

    app = create_app(sim)

    async def setup(app):
        loop = asyncio.get_running_loop()

        def reload_model():
            try:
                sim.reload()
            except Exception:
                logging.exception("MJCF reload failed")

        loop.add_signal_handler(signal.SIGHUP, reload_model)
        try:
            if config.ros:
                from .ros import RosPublisher
                sim.publisher = RosPublisher()
            yield
        finally:
            loop.remove_signal_handler(signal.SIGHUP)
            if sim.publisher:
                sim.publisher.close()
                sim.publisher = None

    app.cleanup_ctx.insert(0, setup)
    web.run_app(app, host="0.0.0.0", port=config.port, shutdown_timeout=2)


if __name__ == "__main__":
    main()
