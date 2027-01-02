"""Local synthetic benchmarks. Run team_browser.journey(30) first for UI samples."""

import ctypes
import json
import math
import os
import platform
import statistics
import time
from pathlib import Path

from try_labs.agents.transport import core, frame, initial
from try_labs.graph import Graph, execute


def sample(fn):
    out = []
    for _ in range(30):
        before = time.perf_counter_ns()
        fn()
        out.append(round((time.perf_counter_ns() - before) / 1e6, 6))
    return out


def counters():
    if os.name != "nt":
        return {}
    handle = ctypes.c_void_p(int(core.proc._handle))
    mem = (ctypes.c_size_t * 12)()
    times = [ctypes.c_ulonglong() for _ in range(4)]
    if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, mem, ctypes.sizeof(mem)):
        raise OSError("Memory probe")
    if not ctypes.windll.kernel32.GetProcessTimes(handle, *map(ctypes.byref, times)):
        raise OSError("Timing probe")
    return {"peak_working_bytes": mem[1], "cpu_ms": (times[2].value + times[3].value) / 10000}


def main():
    base = frame("discover", "cold", initial(), 0, 0)

    def cold():
        core.stop()
        core.call(base)

    graph = Graph()
    data = {"cold": sample(cold), "existing_graph": sample(lambda: execute(graph))}
    s = core.call(base)
    data["warm_discovery"] = sample(lambda: core.call(base))
    for n in [8, 16, 34]:
        short = {**s, "team": s["team"][:n]}
        req = frame("replay", "view", short, 0, 0)
        data[f"projection_{n}"] = sample(lambda req=req: core.call(req))
    req = frame(
        "submit",
        "demo",
        s,
        0,
        0,
        jobs=["gas", "piston", "inverse"],
        facts=[10, 1, 300, 450, 0.01, 300],
    )
    data["route"] = sample(lambda: core.call(req))

    def run():
        state = core.call(req)
        while state["intent"]:
            cmd = frame(
                state["intent"],
                "internal",
                state,
                state["rev"],
                0,
                False,
                index=state["current"],
                attempt=1,
            )
            if cmd["op"] == "finish" and cmd["index"] == 0:
                fixtures.append(cmd)
            state = core.call(cmd)
        assert state["verified"]

    fixtures = []
    data["full_native_protocol"] = sample(run)
    data["pressure_command"] = sample(lambda: core.call(fixtures[0]))
    view = frame("replay", "check", s, 0, 0)
    start = counters()
    t = time.perf_counter()
    for _ in range(500):
        core.call(view)
    rate = round(500 / (time.perf_counter() - t), 2)
    end = counters()
    core.stop()
    ui = json.loads(Path("test-results/team-ui-ms.json").read_text())
    assert len(ui) >= 30
    data["edge_click_to_results"] = ui
    result = {
        "os": platform.system() + " " + platform.release(),
        "logical_cpu": os.cpu_count(),
        "python": platform.python_version(),
        "blood": "0.0.30",
        "roundtrips_per_second": rate,
        "before": start,
        "after": end,
        "milliseconds": data,
    }
    Path("test-results/team-benchmark.json").write_text(json.dumps(result, indent=2) + "\n")
    print({k: v for k, v in result.items() if k != "milliseconds"})
    for k, a in data.items():
        print(f"{k} | {statistics.median(a):.4f} | {sorted(a)[math.ceil(0.95 * len(a)) - 1]:.4f}")


if __name__ == "__main__":
    main()
