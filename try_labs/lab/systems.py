"""Systems models use synthetic local data only."""

import math
import sqlite3
from statistics import median
from time import perf_counter_ns

from try_labs.lab.catalog import choice, register, series
from try_labs.lab.catalog import field as f
from try_labs.plugins.hardware import Hardware, Memory
from try_labs.plugins.physics import Forces, Incline, Physics
from try_labs.plugins.routes import Edge, Links, Network, Roads, Urban


@register(
    "search",
    "Binary search",
    "Computer science",
    "Search a sorted list for a missing number",
    {"values": choice("1,2,4,4,8,16"), "target": f(3, "number")},
    {"index": "index", "comparisons": "count"},
    "Halve the remaining interval after each probe",
    "Sorted finite values, zero-based index. Returns a matching occurrence or −1.",
    "Binary search invariant",
)
def search(values, target, seed):
    data = [float(v) for v in values.split(",")] if values.strip() else []
    if sorted(data) != data or len(data) > 256 or not all(math.isfinite(v) for v in data):
        raise ValueError("Use up to 256 sorted finite numbers")
    l, r = 0, len(data) - 1
    rows = []
    while l <= r:
        m = (l + r) // 2
        rows.append({"probe": len(rows) + 1, "index": m, "left": l, "right": r, "value": data[m]})
        if data[m] == target:
            return [m, len(rows)], rows, ["Found"]
        if data[m] < target:
            l = m + 1
        else:
            r = m - 1
    return [-1, len(rows)], rows, ["Not found"]


@register(
    "memory",
    "Laptop layouts",
    "Hardware",
    "Compare four laptop layouts",
    {"target": f(40, "GB", 1, 4096, 1)},
    {"feasible": "count", "rejected": "count", "unresolved": "count"},
    "Compare module layouts with firmware and controller limits",
    "Four synthetic devices. Use the detailed hardware editor for image evidence and corrections.",
    "Trylabs devices.csv",
)
def memory(target, seed):
    result = Memory().run(Hardware(target_gb=target))
    return (
        [
            sum(row["status"] == s for row in result.rows)
            for s in ("feasible", "rejected", "unresolved")
        ],
        result.rows,
        result.notes,
    )


@register(
    "weights",
    "Inference memory",
    "AI and machine learning",
    "Estimate memory for 8 billion parameters at 4 bits",
    {
        "billions": f(8, "billion", 0.01, 1000),
        "bits": f(4, "bits", 1, 32, 1),
        "context": f(4096, "tokens", 1, 1000000, 1),
        "layers": f(32, "layers", 1, 512, 1),
        "heads": f(8, "heads", 1, 256, 1),
        "width": f(128, "channels", 1, 1024, 1),
        "overhead": f(2, "GiB", 0, 512),
        "ram": f(16, "GiB", 0, 4096),
        "vram": f(8, "GiB", 0, 4096),
    },
    {
        "bytes": "B",
        "weights": "GB",
        "cache": "GiB",
        "working": "GiB",
        "ram_margin": "GiB",
        "vram_margin": "GiB",
    },
    "Bytes = parameters × bits / 8 · KV bytes = 4 × layers × heads × width × tokens",
    "Packed weights and FP16 cache, batch one. Separate CPU and GPU placement scenarios. No guaranteed fit or speed.",
    "Trylabs hardware model · packed tensor dimensions",
)
def weights(billions, bits, context, layers, heads, width, overhead, ram, vram, seed):
    result = Memory().run(
        Hardware(
            parameters_b=billions,
            bits=bits,
            context=context,
            layers=layers,
            kv_heads=heads,
            head_dim=width,
            runtime_gib=overhead,
        )
    )
    size, cache, working = [x.value for x in result.metrics]
    return (
        [size * 2**30, size * 2**30 / 1e9, cache, working, ram - working, vram - working],
        series(
            "context tokens",
            "working GiB",
            0,
            context,
            lambda t: size + overhead + cache * t / context,
        ),
        ["Decimal GB and binary GiB. Runtime overhead is an input."],
    )


@register(
    "workload",
    "Workload power",
    "Hardware",
    "Estimate workload power from duty cycle",
    {"active": f(25, "W", 0), "idle": f(5, "W", 0), "duty": f(0.5, "ratio", 0, 1, 0.01)},
    {"power": "W"},
    "P = idle + (active − idle) × duty",
    "Explicit assumed wattage. Cannot infer power from RAM capacity.",
    "Time-weighted average",
)
def workload(active, idle, duty, seed):
    return (
        [idle + (active - idle) * duty],
        series("duty", "W", 0, 1, lambda t: idle + (active - idle) * t),
        [],
    )


@register(
    "fluid",
    "Fluid queue",
    "Cloud and DevOps",
    "Model 120 arrivals per second against 100 per second",
    {
        "arrivals": f(120, "requests/s", 0),
        "service": f(100, "requests/s", 0.01),
        "duration": f(10, "s", 0, 600),
    },
    {"backlog": "requests", "wait": "ms"},
    "Q = max(0, λ − μ)t · wait = Q / μ",
    "Initially empty, no drops. End-of-window virtual waiting time, separate from seeded replica trials.",
    "Fluid conservation",
)
def fluid(arrivals, service, duration, seed):
    v = max(0, arrivals - service)
    return (
        [v * duration, 1000 * v * duration / service],
        series("time s", "backlog", 0, duration, lambda t: v * t),
        [],
    )


@register(
    "latency",
    "Network detour",
    "Networking",
    "Route through 5 ms and 7 ms links",
    {
        "first": f(5, "ms", 0.01, 10000),
        "second": f(7, "ms", 0.01, 10000),
        "direct": f(20, "ms", 0.01, 10000),
        "queue": f(0, "ms", 0, 1e15),
        "closed": choice("None", "None", "A-B", "B-C", "A-C"),
    },
    {"delay": "ms", "total": "ms"},
    "Path = min(available propagation sums) · total = path + queue",
    "One-way fixed delay plus explicit waiting time for the same request. No real traffic.",
    "Trylabs synthetic triangle · Dijkstra",
    "network",
)
def latency(first, second, direct, queue, closed, seed):
    edges = [
        Edge(a="A", b="B", cost=first),
        Edge(a="B", b="C", cost=second),
        Edge(a="A", b="C", cost=direct),
    ]
    r = Links().run(
        Network(edges=edges, closed=[] if closed == "None" else [closed], destination="C", packets=1)
    )
    d = r.rows[1]["propagation ms"]
    return (
        [d, d + queue],
        r.rows,
        ["FIFO rows also include packet serialization. Total uses propagation plus queue only."],
    )


@register(
    "database",
    "Index comparison",
    "Data and databases",
    "Compare a scan with an indexed lookup",
    {"size": f(1000, "rows", 10, 10000, 1), "target": f(7, "key", 0, 15000, 1)},
    {"matches": "count", "scan_rows": "rows", "indexed_matches": "rows"},
    "SELECT by unique synthetic key before and after indexing",
    "In-memory SQLite. Median of seven warmed reads per plan. Timings vary and are excluded from model ports.",
    "SQLite query planner · sqlite.org/queryplanner.html",
)
def database(size, target, seed):
    db = sqlite3.connect(":memory:")
    rows = []
    try:
        db.execute("CREATE TABLE observations(k INTEGER, v INTEGER)")
        db.executemany("INSERT INTO observations VALUES (?, ?)", ((i, i * i) for i in range(size)))
        sql = "SELECT k,v FROM observations WHERE k=?"
        for mode in ("scan", "index"):
            if mode == "index":
                db.execute("CREATE UNIQUE INDEX by_key ON observations(k)")
            plan = db.execute("EXPLAIN QUERY PLAN " + sql, (target,)).fetchone()[3]
            result = db.execute(sql, (target,)).fetchall()
            if mode == "scan":
                original = result
            elif result != original:
                raise ValueError("Index result mismatch")
            times = []
            for _ in range(7):
                t = perf_counter_ns()
                db.execute(sql, (target,)).fetchall()
                times.append((perf_counter_ns() - t) / 1000)
            rows.append(
                {"mode": mode, "plan": plan, "median μs": median(times), "matches": len(result)}
            )
        return (
            [len(result), size, len(result)],
            rows,
            [
                "Identical results. Scan rows are inferred from the full scan plan. Index matches do not count B-tree page reads."
            ],
        )
    finally:
        db.close()


@register(
    "roads",
    "Street detour",
    "Urban transport",
    "Compare a road closure",
    {"closure": choice("B-D", "A-B", "A-C", "B-D", "C-D", "B-C", "Isolate A", "None")},
    {"duration": "min", "detour": "min"},
    "Minimum path sum before and after closure",
    "Static undirected graph. No congestion or real-world navigation.",
    "Trylabs CC0 street fixture",
)
def roads(closure, seed):
    blocked = ["A-B", "A-C"] if closure == "Isolate A" else [] if closure == "None" else [closure]
    r = Roads().run(Urban(closed=blocked))
    return [r.rows[1]["minutes"], r.metrics[0].value], r.rows, r.notes


@register(
    "ramp",
    "Ramp motion",
    "Physics",
    "Slide a block down a ramp",
    {
        "angle": f(30, "°", 0, 90),
        "gravity": f(9.81, "m/s²", 0, 100, 0.01),
        "friction": f(0, "ratio", 0, 3, 0.01),
        "duration": f(2, "s", 0.1, 6, 0.01),
    },
    {"distance": "m", "speed": "m/s"},
    "a = g(sin θ − μ cos θ) after breakaway",
    "Equal static and kinetic coefficients. Use the incline studio for independent coefficients and time forks.",
    "Original incline.v1 · OpenStax University Physics I",
)
def ramp(angle, gravity, friction, duration, seed):
    p = Physics()
    s = Incline(
        duration_s=duration,
        baseline=Forces(
            gravity_m_s2=gravity, angle_deg=angle, mu_static=friction, mu_kinetic=friction
        ),
    )
    result = p.run(s)
    p.validate_result(s, result)
    return [result.metrics[0].value, result.metrics[1].value], result.rows, result.checks


@register(
    "fit",
    "Sensor calibration",
    "Probability and statistics",
    "Fit a line to sensor readings",
    {"data": choice("time s,distance m\n0,1\n1,3\n2,5\n3,7")},
    {"slope": "y/x", "intercept": "y", "rmse": "y", "held_out_error": "y"},
    "Least squares · y = slope × x + intercept. Last row reserved for validation.",
    "Two numeric columns with headers and 4–100 observations. Units follow the headers. Assumes a linear response, no causal inference.",
    "Ordinary least squares normal equations",
)
def fit(data, seed):
    import csv
    from statistics import linear_regression

    try:
        header, *raw = list(csv.reader(data.strip().splitlines(), strict=True))
        x_name, y_name = [v.strip() for v in header]
        pairs = [(float(x), float(y)) for x, y in raw]
        if not (
            4 <= len(pairs) <= 100
            and all(0 < len(k) <= 60 for k in (x_name, y_name))
            and all(abs(v) <= 1e12 for row in pairs for v in row)
        ):
            raise ValueError
        slope, intercept = linear_regression(*zip(*pairs[:-1], strict=True))
    except (ValueError, csv.Error, ArithmeticError) as exc:
        raise ValueError(
            "Use two CSV headers, 4–100 numeric pairs and varying training x values"
        ) from exc
    rows = []
    for x, y in pairs:
        pred = intercept + slope * x
        rows.append(
            {"x": x, "observed": y, "predicted": pred, "residual": y - pred, "set": "training"}
        )
    rows[-1]["set"] = "validation"
    rmse = math.sqrt(sum(r["residual"] ** 2 for r in rows[:-1]) / (len(rows) - 1))
    return (
        [slope, intercept, rmse, rows[-1]["residual"]],
        rows,
        [
            f"x = {x_name} · y = {y_name}. Residual = observed − predicted. RMSE uses training rows only."
        ],
    )
