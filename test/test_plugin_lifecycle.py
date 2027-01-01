import asyncio
import signal
import sys
from contextlib import ExitStack, asynccontextmanager
from types import SimpleNamespace

import pytest

import mjviz
from mj_devkit import io, output
from mjviz import SIMULATION, Simulation
from mjviz import __main__ as cli


@pytest.fixture
def lifecycle(monkeypatch, tmp_path):
    entry = tmp_path / "scene.xml"
    entry.write_text('<mujoco><option timestep="0.01"/></mujoco>')
    monkeypatch.setenv("MJ_MODEL", str(entry))
    events = []

    class Hub:
        def __init__(self, data):
            self.data = data

        def step(self, stamp, *, physics_step, synchronized):
            events.append(("step", stamp, physics_step, synchronized))

        def close(self):
            events.append(("hub.close", self.data))

    class Plugin:
        def __init__(self, data):
            self.data = data

        def register_output(self, hub):
            events.append(("register", self.data, hub.data))

        def publish_step(self, model, data):
            assert data is self.data
            events.append(("publish_step", model, data.time))

        def publish(self, model, data):
            events.append(("publish", data))

        def close(self):
            events.append(("plugin.close", self.data))

    def setup_output(*, model, data):
        events.append(("hub", model, data))
        return Hub(data)

    def hook(model, data, config, **kwargs):
        events.append(("plugin", model, data, kwargs))
        return Plugin(data)

    monkeypatch.setattr(io, "load_io_plugin", lambda: hook)
    monkeypatch.setattr(output, "setup_output", setup_output)
    monkeypatch.setattr(mjviz, "setup_output", setup_output, raising=False)
    return events, setup_output, entry


def test_attach_io_registers_existing_hub_after_adding_close(lifecycle):
    events, setup_output, _ = lifecycle
    sim = SimpleNamespace(model=object(), data=object(), config=SimpleNamespace(chassis=None))
    sim.output = setup_output(model=sim.model, data=sim.data)

    with ExitStack() as stack:
        def cleanup(callback, *args):
            if callback.__name__ == "close":
                events.append(("add_close",))
            stack.callback(callback, *args)

        io.attach_io(sim, cleanup)
    assert events == [
        ("hub", sim.model, sim.data),
        ("plugin", sim.model, sim.data, {}),
        ("add_close",),
        ("register", sim.data, sim.data),
        ("plugin.close", sim.data),
    ]


def test_attach_io_without_hub_does_not_create_one(lifecycle):
    events, _, _ = lifecycle
    sim = SimpleNamespace(model=object(), data=object(), output=None,
                          config=SimpleNamespace(chassis=None))
    with ExitStack() as stack:
        io.attach_io(sim, stack.callback)
        assert sim.output is None
    assert events == [("plugin", sim.model, sim.data, {}), ("plugin.close", sim.data)]


@pytest.mark.parametrize("mode", ["headless", "stream"])
def test_cli_attaches_plugin_after_creating_hub(monkeypatch, lifecycle, mode):
    events, _, _ = lifecycle
    monkeypatch.setattr(sys, "argv", ["mjviz", mode, *(["--steps", "1"] if mode == "headless" else [])])

    def run_app(app, **kwargs):
        async def run():
            async with _stream_io(app):
                pass
        asyncio.run(run())

    monkeypatch.setattr(cli.web, "run_app", run_app)
    cli.main()
    _, model, data = events[0]
    assert events[:3] == [("hub", model, data), ("plugin", model, data, {}),
                          ("register", data, data)]
    assert events[-2:] == [("plugin.close", data), ("hub.close", data)]


def test_headless_outputs_every_completed_step(monkeypatch, lifecycle):
    events, _, _ = lifecycle
    advance = Simulation.advance

    def advance_with_distinct_counter(sim):
        advance(sim)
        sim.physics_step += 100

    monkeypatch.setattr(Simulation, "advance", advance_with_distinct_counter)
    monkeypatch.setattr(sys, "argv", ["mjviz", "headless", "--steps", "3"])
    cli.main()
    _, model, data = events[0]
    assert [event for event in events if event[0] == "publish_step"] == [
        ("publish_step", model, .01),
        ("publish_step", model, .02),
        ("publish_step", model, .03),
    ]
    assert [event for event in events if event[0] in ("step", "publish")] == [
        ("step", .01, 1, True), ("publish", data),
        ("step", .02, 2, True), ("publish", data),
        ("step", .03, 3, True), ("publish", data),
    ]


@pytest.mark.parametrize(("rate", "frames"), [("10", [1]), ("50", [1, 4])])
def test_stream_publishes_each_catch_up_step(monkeypatch, lifecycle, rate, frames):
    events, _, _ = lifecycle
    monkeypatch.setenv("MJ_WS_RATE_HZ", rate)
    sim = Simulation(mjviz.Config.from_env())

    async def run():
        loop = asyncio.get_running_loop()
        now = 0.0

        async def stall(delay):
            nonlocal now
            now += .035

        with monkeypatch.context() as clock:
            clock.setattr(loop, "time", lambda: now)
            clock.setattr(asyncio, "sleep", stall)
            await sim.run(should_quit=lambda: now > .035)

    with sim.open_io():
        asyncio.run(run())
    assert sim.physics_step == 4
    assert [event for event in events if event[0] == "publish_step"] == [
        ("publish_step", sim.model, step * .01) for step in range(1, 5)
    ]
    assert [event[2] for event in events if event[0] == "step"] == frames
    assert events.count(("publish", sim.data)) == len(frames)


def test_publish_only_plugin(monkeypatch, lifecycle):
    published = []
    plugin = SimpleNamespace(publish=lambda model, data: published.append(data.time))
    monkeypatch.setattr(io, "load_io_plugin", lambda: lambda model, data, config: plugin)
    sim = Simulation(mjviz.Config.from_env())
    with sim.open_io():
        sim.advance()
        assert published == []
        sim.publish_io()
        assert published == [.01]


def test_publish_step_error_propagates_after_step(monkeypatch, lifecycle):
    sim = Simulation(mjviz.Config.from_env())

    def publish_step(model, data):
        assert sim.physics_step == 1
        assert data.time == .01
        raise RuntimeError("publish_step failed")

    plugin = SimpleNamespace(publish_step=publish_step)
    monkeypatch.setattr(io, "load_io_plugin", lambda: lambda model, data, config: plugin)
    with sim.open_io(), pytest.raises(RuntimeError, match="publish_step failed"):
        sim.advance()


@pytest.mark.parametrize("via_signal", [True, False])
def test_stream_reloads_plugin_and_hub(monkeypatch, lifecycle, via_signal):
    events, _, entry = lifecycle
    monkeypatch.setattr(sys, "argv", ["mjviz", "stream"])

    def run_app(app, **kwargs):
        async def run():
            loop = asyncio.get_running_loop()
            handlers = {}
            monkeypatch.setattr(loop, "add_signal_handler", handlers.__setitem__)
            monkeypatch.setattr(loop, "remove_signal_handler", handlers.pop)
            async with _stream_io(app):
                sim = app[SIMULATION]
                old_model, old_data = sim.model, sim.data
                sim.advance()
                entry.write_text('<mujoco><option timestep="0.02"/></mujoco>')
                if via_signal:
                    handlers[signal.SIGHUP]()
                else:
                    sim.reload()
                new_model, new_data = sim.model, sim.data
                assert new_model is not old_model and new_data is not old_data
                assert new_model.opt.timestep == .02
                sim.advance()
                assert events[3:] == [
                    ("publish_step", old_model, .01),
                    ("plugin.close", old_data), ("hub.close", old_data),
                    ("hub", new_model, new_data), ("plugin", new_model, new_data, {}),
                    ("register", new_data, new_data),
                    ("publish_step", new_model, .02),
                ]
            sim.advance()
            assert events[-2:] == [("plugin.close", new_data), ("hub.close", new_data)]
        asyncio.run(run())

    monkeypatch.setattr(cli.web, "run_app", run_app)
    cli.main()


@asynccontextmanager
async def _stream_io(app):
    context = app.cleanup_ctx[0](app)
    await anext(context)
    try:
        yield
    finally:
        await context.aclose()
