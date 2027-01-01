import os
import subprocess
import sys
import time

from try_labs import store
from try_labs.contracts import Result
from try_labs.registry import REGISTRY, adapter


class InputError(ValueError):
    pass


def compute(rid, attempt, raw, timeout=60):
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"WINDIR", "SYSTEMROOT", "TEMP", "TMP", "LANG", "PATH"}
    }
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "try_labs.compute"],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:
        data = raw.encode()
        try:
            while True:
                try:
                    out, _ = proc.communicate(data, timeout=0.5)
                    if proc.returncode == 3 and len(out) <= 640:
                        raise InputError(out.decode())
                    if proc.returncode or len(out) > 2000000:
                        raise RuntimeError("Child failed")
                    return Result.model_validate_json(out)
                except subprocess.TimeoutExpired:
                    data = None
                    if time.monotonic() > deadline:
                        raise TimeoutError
                    with store.transaction(True) as db:
                        db.execute("update heartbeat set seen=? where id=1", (time.time(),))
                        if not db.execute(
                            "select 1 from runs where id=? and attempt=? and state='running' and lease>?",
                            (rid, attempt, time.time()),
                        ).fetchone():
                            return None
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def work():
    job = store.claim()
    if not job:
        return False
    rid, attempt, raw = job
    try:
        s = adapter.validate_json(raw)
        r = compute(rid, attempt, raw)
        if r is None or not store.publish(rid, attempt, "validating", "Checking engine invariants"):
            return True
        p = REGISTRY[s.domain]
        p.validate_result(s, r)
        store.publish(rid, attempt, "succeeded", " · ".join(r.checks), p.export(r))
    except InputError as exc:
        store.publish(rid, attempt, "failed", str(exc))
    except Exception as exc:  # noqa: BLE001 - contain trusted plugin failures
        store.publish(
            rid, attempt, "failed", f"Calculation failed ({type(exc).__name__}). Check input limits."
        )
    return True


if __name__ == "__main__":
    store.init()
    while True:
        if not work():
            time.sleep(0.3)
