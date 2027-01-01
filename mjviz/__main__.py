import argparse
import asyncio
import logging
import os
import signal
import time

from mj_devkit.output import resolve_output_mode

import mujoco
from aiohttp import web

from . import Config, Simulation, create_app


def main():
    parser = argparse.ArgumentParser(prog="mj-up")
    parser.add_argument("mode", choices=("gui", "headless", "stream"), nargs="?")
    parser.add_argument("--print-config", action="store_true", help="show resolved settings and exit")
    parser.add_argument("--steps", type=int, help="stop headless mode after this many steps")
    args = parser.parse_args()
    if args.mode is None and not args.print_config:
        parser.error("mode is required unless --print-config is used")
    if args.steps is not None and (args.mode != "headless" or args.steps <= 0):
        parser.error("--steps requires headless mode and a positive count")
    try:
        resolve_output_mode()
        config = Config.from_env()
        if args.print_config:
            print(f"MJ_MODEL={config.entry}")
            print(f"MJ_WS_BIND={config.bind}")
            print(f"MJ_WS_PORT={config.port}")
            print(f"MJ_WS_RATE_HZ={config.rate}")
            print(f"MJ_WS_AUTH_KEY={'set' if config.key else 'unset'}")
            return
        if args.mode == "gui":
            os.execlp("simulate", "simulate", str(config.entry))
        sim = Simulation(config)
        if args.mode == "headless":
            with sim.open_io():
                deadline = time.monotonic()
                steps = 0
                while args.steps is None or steps < args.steps:
                    sim.advance()
                    steps += 1
                    sim.publish_io(physics_step=steps)
                    deadline = max(deadline + sim.model.opt.timestep, time.monotonic())
                    time.sleep(max(0, deadline - time.monotonic()))
            return
    except (OSError, ValueError, mujoco.FatalError) as error:
        parser.exit(2, f"mj-up: {error}\n")

    app = create_app(sim)

    async def setup(app):
        loop = asyncio.get_running_loop()

        with sim.open_io():

            def reload_model():
                try:
                    sim.reload()
                except Exception:
                    logging.exception("MJCF reload failed")

            loop.add_signal_handler(signal.SIGHUP, reload_model)
            try:
                yield
            finally:
                loop.remove_signal_handler(signal.SIGHUP)

    app.cleanup_ctx.insert(0, setup)
    web.run_app(app, host=config.bind, port=config.port, shutdown_timeout=2)


if __name__ == "__main__":
    main()
