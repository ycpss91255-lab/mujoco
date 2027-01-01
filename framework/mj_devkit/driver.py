"""MuJoCo driver lifecycle."""

import asyncio
import inspect
import os
import signal
import sys
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import ExitStack
from dataclasses import replace


class MjDriver:
    MODEL = None
    ignore_sigterm_on_exit = False

    def __init__(self, model=None):
        if model is not None:
            self.MODEL = model
        self._should_quit = False

    def setup(self, model, data):
        """Initialize the driver with the compiled model and simulation data."""

    def shutdown(self):
        """Release resources created by setup."""

    def _stop(self, *_):
        self._should_quit = True

    async def main(self):
        """Advance physics in real time until a termination signal arrives."""
        await self.sim.run(should_quit=lambda: self._should_quit,
                           report_progress=os.getenv("MJ_STREAM", "0") != "1")

    async def _run_main(self):
        runner = None
        try:
            if os.getenv("MJ_STREAM", "0") == "1":
                from aiohttp import web
                from mjviz import create_app

                runner = web.AppRunner(create_app(self.sim, run_simulation=False),
                                       shutdown_timeout=2)
                await runner.setup()
                await web.TCPSite(runner, self.sim.config.bind, self.sim.config.port).start()
            result = self.main()
            if inspect.isawaitable(result):
                await result
        finally:
            if runner is not None:
                await runner.cleanup()

    def run(self):
        """Run the lifecycle and return a process exit status."""
        try:
            with ExitStack() as cleanup:
                for signum in (signal.SIGINT, signal.SIGTERM):
                    previous = signal.signal(signum, self._stop)
                    if self.ignore_sigterm_on_exit and signum == signal.SIGTERM:
                        previous = signal.SIG_IGN
                    cleanup.callback(signal.signal, signum, previous)
                if not self._prepare(cleanup):
                    return 2
                cleanup.callback(self.shutdown)
                self.setup(self.sim.model, self.sim.data)
                asyncio.run(self._run_main())
        except Exception:
            traceback.print_exc()
            return 1
        return 0

    def _prepare(self, cleanup):
        from mjviz import Config, Simulation

        from .output import resolve_output_mode

        resolve_output_mode()
        env = dict(os.environ)
        chassis = None
        if self.MODEL is not None:
            entry = Path(self.MODEL)
            if entry.suffix.lower() in {".yaml", ".yml"}:
                from .scene import build_mjcf, load_scene, scene_chassis

                stage = cleanup.enter_context(TemporaryDirectory(prefix="mj-scene-"))
                roots = [*env.get("MODEL_PATH", "").split(os.pathsep), entry.resolve().parent]
                scene = load_scene(entry)
                entry = build_mjcf(scene, stage, roots)
                chassis = scene_chassis(scene)
            env["MJ_MODEL"] = str(entry)
        try:
            config = Config.from_env(env)
        except ValueError as error:
            print(f"mj-up: {error}", file=sys.stderr)
            return False
        self.sim = Simulation(replace(config, chassis=chassis))
        cleanup.enter_context(self.sim.open_io())
        return True

    @property
    def output(self):
        return self.sim.output
