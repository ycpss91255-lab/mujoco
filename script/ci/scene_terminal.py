"""Send Ctrl-C from a controlling PTY and check the Compose workload exited."""

import errno
import os
import pty
import select
import signal
import subprocess
import sys
import time


def check_terminal(container, scene, *args):
    child, terminal = pty.fork()
    if child == 0:
        os.execvp("just", ["just", "run", "scene", scene, *args])
    reaped = False
    log = bytearray()

    def read_output():
        if select.select([terminal], [], [], .25)[0]:
            try:
                log.extend(os.read(terminal, 8192).replace(b"\r", b""))
            except OSError as error:
                if error.errno != errno.EIO:
                    raise

    try:
        deadline = time.monotonic() + 30
        while log.count(b"MuJoCo stepping: time=") < 2:
            if time.monotonic() >= deadline:
                raise RuntimeError("Scene did not start stepping in the PTY")
            read_output()
        os.write(terminal, b"\x03")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            read_output()
            pid, status = os.waitpid(child, os.WNOHANG)
            if pid:
                reaped = True
                break
        if not reaped:
            raise RuntimeError("just run scene did not return after Ctrl-C")
        processes = subprocess.check_output(["docker", "top", container, "-eo", "pid,args"], text=True)
        if "mj_devkit.run_scene" in processes:
            raise RuntimeError(f"Ctrl-C orphaned run_scene in the container:\n{processes}")
        if os.waitstatus_to_exitcode(status) != 0:
            raise RuntimeError(f"just run scene exited with status {os.waitstatus_to_exitcode(status)}")
        print("Ctrl-C stopped just run scene and its container workload")
    finally:
        print(log.decode(errors="replace"), end="")
        if not reaped:
            os.killpg(child, signal.SIGKILL)
            os.waitpid(child, 0)
        os.close(terminal)


if __name__ == "__main__":
    check_terminal(*sys.argv[1:])
