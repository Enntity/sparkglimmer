# SPDX-License-Identifier: AGPL-3.0-only
"""Single-user Linux process control for the SparkGlimmer Atlas server."""

import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

WORK = Path(os.environ["SPARKGLIMMER_HOME"])
STATE = WORK / "service.json"
LOG = WORK / "service.log"


def birth(pid: int):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[-1].split()[19]
    except (FileNotFoundError, ProcessLookupError):
        return None


def alive(state: dict) -> bool:
    pid = state["pid"]
    try:
        return bool(state["birth"]) and birth(pid) == state["birth"] and os.getpgid(pid) == pid
    except ProcessLookupError:
        return False


def health(state: dict) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{state['port']}/health", timeout=3) as r:
        info = json.load(r)
        if info.get("status") != "ready" or info.get("model") != state["model"]:
            raise ValueError("Another process owns this address")
        return info


def stop(state: dict) -> None:
    if alive(state):
        os.kill(state["pid"], signal.SIGTERM)
        for _ in range(3000):
            if not alive(state):
                break
            time.sleep(0.1)
        else:
            raise SystemExit("Server did not exit. Inspect ./start.sh logs")
    STATE.unlink(missing_ok=True)


def main(action: str, command: list[str]) -> None:
    state = json.loads(STATE.read_text()) if STATE.exists() else None
    running = state and alive(state)
    if action == "stop":
        if state:
            stop(state)
        print("SparkGlimmer stopped")
    elif action == "status":
        print(json.dumps(health(state)) if running else "SparkGlimmer stopped")
    elif running:
        raise SystemExit("SparkGlimmer already running. Stop it before changing modes.")
    else:
        port = int(os.environ["PORT"])
        model = os.environ.get("SERVED_MODEL_NAME", "sparkglimmer")
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", port))
        with LOG.open("ab") as log:
            child = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        state = {
            "pid": child.pid,
            "birth": birth(child.pid),
            "port": port,
            "model": model,
        }
        try:
            STATE.write_text(json.dumps(state))
            for _ in range(900):
                if child.poll() is not None:
                    raise SystemExit("Startup failed. Inspect ./start.sh logs")
                try:
                    info = health(state)
                except OSError:
                    time.sleep(1)
                    continue
                print(f"SparkGlimmer ready at http://127.0.0.1:{port}/v1 ({info['model']})")
                return
            raise SystemExit("Startup timed out. Inspect ./start.sh logs")
        except BaseException:
            if child.poll() is None and alive(state):
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=20)
            STATE.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / "service.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main(sys.argv[1], sys.argv[2:])
