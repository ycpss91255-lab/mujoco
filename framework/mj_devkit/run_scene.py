"""Run an MJCF model or YAML scene with a MuJoCo driver."""

import argparse
import importlib.util
import sys
from pathlib import Path

from .default_driver import DefaultSceneDriver
from .driver import MjDriver


def load_driver_class(driver_path):
    path = Path(driver_path).resolve()
    spec = importlib.util.spec_from_file_location("_mj_scene_driver", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load Python driver from {path}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(spec.name)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        if previous is None:
            del sys.modules[spec.name]
        else:
            sys.modules[spec.name] = previous
        raise
    classes = {
        cls for cls in vars(module).values()
        if isinstance(cls, type) and cls.__module__ == spec.name and issubclass(cls, MjDriver)
    }
    if len(classes) != 1:
        raise ValueError(f"{path} must define exactly one MjDriver subclass, found {len(classes)}")
    return classes.pop()


def build_driver(model_path, driver_path=None):
    if driver_path is None:
        return DefaultSceneDriver(model_path)
    driver = load_driver_class(driver_path)()
    if not driver.MODEL:
        driver.MODEL = model_path
    return driver


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="MJCF or Scene YAML to open")
    parser.add_argument("--driver", help="Python file defining one MjDriver subclass")
    args = parser.parse_args(argv)
    try:
        driver = build_driver(args.model, args.driver)
    except (OSError, ValueError) as error:
        parser.exit(1, f"run_scene: {error}\n")
    if __name__ == "__main__":
        driver.ignore_sigterm_on_exit = True
    return driver.run()


if __name__ == "__main__":
    sys.exit(main())
