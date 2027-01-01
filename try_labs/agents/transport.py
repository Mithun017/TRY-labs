"""Private versioned Blood transport. No network or model credentials."""

import json
import os
import subprocess
import threading
from pathlib import Path

BINARY = Path(__file__).parent / "bin" / ("team.exe" if os.name == "nt" else "team")


class Offline(RuntimeError):
    pass


def wire(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False)


def initial():
    return {key: [] for key in ("team", "orders", "values", "facts", "series", "check")}


def frame(op, key, state, expected, now, user=True, **kw):
    request = {
        "version": 1,
        "id": key,
        "state": state,
        "op": op,
        "expected": expected,
        "now": now,
        "user": user,
        "facts": [],
        "jobs": [],
        "deps": [],
        "units": [],
        "mentions": [],
    }
    request.update(kw)
    return request


class Core:
    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None

    def stop(self):
        with self.lock:
            self._close()

    def _close(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait(timeout=2)
            self.proc.stdin.close()
            self.proc.stdout.close()
            self.proc = None

    def call(self, req):
        data = wire(req).encode() + b"\n"
        if len(data) > 65536:
            raise ValueError("Team frame exceeds 64 KiB")
        if not self.lock.acquire(timeout=2):
            raise Offline("Team is busy. Retry shortly.")
        try:
            if self.proc and self.proc.poll() is not None:
                self._close()
                raise Offline("Team process stopped. Retry to reconnect.")
            if self.proc is None:
                self.proc = subprocess.Popen(
                    [str(BINARY.resolve())],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    env={
                        k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}
                    },
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            timer = threading.Timer(3, self.proc.kill)
            timer.start()
            try:
                self.proc.stdin.write(data)
                self.proc.stdin.flush()
                raw = self.proc.stdout.readline(65537)
                if len(raw) > 65536 or not raw.endswith(b"\n"):
                    raise Offline("Invalid Blood response")
                reply = json.loads(raw)
                if (
                    reply.get("id") != req["id"]
                    or reply.get("version") != 1
                    or reply.get("engine") != "team-1.0.0"
                ):
                    raise Offline("Incompatible team engine")
            finally:
                timer.cancel()
            if reply["error"]:
                raise ValueError(reply["error"])
            return reply["state"]
        except (OSError, Offline, json.JSONDecodeError, KeyError, AttributeError) as exc:
            self._close()
            raise Offline("Blood team unavailable. Check installation and reconnect.") from exc
        finally:
            self.lock.release()


core = Core()
