"""Discrete events in seconds. The admission database precedes the worker pool."""

from heapq import heappop, heappush
from math import ceil
from random import Random
from statistics import mean, pstdev
from typing import Literal

from pydantic import Field, model_validator

from try_labs.contracts import Metric, Plugin, Result, Spec


class Cloud(Spec):
    domain: Literal["cloud.queue"] = "cloud.queue"
    engine: Literal["queue.v1"] = "queue.v1"
    rpm: int = Field(6000, ge=0, le=100000)
    replicas: int = Field(4, ge=1, le=32)
    loss: int = Field(2, ge=0, le=32)
    fail_s: int = Field(300, ge=0, le=600)
    recover_s: int = Field(345, ge=1, le=1200)
    horizon_s: int = Field(360, ge=1, le=600)
    service_ms: float = Field(32, ge=0.1, le=3000)
    db_rps: int = Field(3000, ge=1, le=100000)
    timeout_ms: int = Field(350, ge=1, le=10000)
    retries: int = Field(1, ge=0, le=2)
    queue_limit: int = Field(64, ge=0, le=5000)
    max_extra: int = Field(2, ge=1, le=3)

    @model_validator(mode="after")
    def budget(self):
        if (
            self.loss > self.replicas
            or self.fail_s >= self.recover_s
            or self.fail_s >= self.horizon_s
        ):
            raise ValueError("Check replica loss, outage start and recovery time")
        if self.rpm * self.horizon_s / 60 * (2 * (2 + self.max_extra) + 1) > 6500000:
            raise ValueError(
                "Reduce duration, load or search budget to at most 6.5 million logical requests"
            )
        return self


def trial(s, seed, extra=0, healthy=False):
    arrivals = Random(seed)
    service = Random(seed + 100000)
    retry_service = Random(seed + 200000)
    n = s.replicas + extra
    available = [0.0] * n
    latency = []
    waiting = []
    retries = []
    interval = 60 / s.rpm if s.rpm else 0.0
    total = int(s.horizon_s * s.rpm / 60)
    seq = attempts = failed = dropped = peak = 0
    next_t = arrivals.random() * interval if total else float("inf")
    db_free = busy = 0.0
    first = None
    horizon = s.horizon_s
    timeout = s.timeout_ms / 1000
    while seq < total or retries:
        if retries and retries[0][0] <= next_t:
            t, origin, k = heappop(retries)
            service_time = retry_service.expovariate(1000 / s.service_ms)
        else:
            t = origin = next_t
            k = 0
            seq += 1
            next_t = (seq + arrivals.random()) * interval if seq < total else float("inf")
            service_time = service.expovariate(1000 / s.service_ms)
        if t >= horizon:
            break
        attempts += 1
        admission = max(t, db_free) + 1 / s.db_rps
        db_free = admission
        down = not healthy and s.fail_s <= admission < s.recover_s
        active = n - s.loss if down else n
        while waiting and waiting[0] <= admission:
            heappop(waiting)
        reason = "timeout"
        finish = t + timeout
        if admission < finish:
            if not active:
                reason = "drop"
            else:
                worker = min(range(active), key=available.__getitem__)
                start = max(admission, available[worker])
                if start > admission and len(waiting) >= s.queue_limit:
                    reason = "drop"
                elif start < finish:
                    if start > admission:
                        heappush(waiting, start)
                        peak = max(peak, len(waiting))
                    end = start + service_time
                    available[worker] = min(end, finish)
                    busy += max(0.0, min(end, finish, horizon) - start)
                    if end <= finish:
                        if end <= horizon:
                            latency.append((end - origin) * 1000)
                            if origin >= s.recover_s:
                                first = end if first is None else min(first, end)
                        continue
        when = admission if reason == "drop" else finish
        if when >= horizon:
            continue
        if k < s.retries:
            heappush(retries, (when + 0.025 * (k + 1), origin, k + 1))
        elif reason == "drop":
            dropped += 1
        else:
            failed += 1
    latency.sort()
    success = len(latency)
    outstanding = total - success - failed - dropped
    if outstanding < 0 or seq != total:
        raise ValueError("Request imbalance")

    def quantile(q):
        return round(latency[ceil(q * success) - 1], 3) if success else "—"

    return {
        "scenario": "Healthy" if healthy else ("Loss" if not extra else f"Loss + {extra} spare"),
        "seed": seed,
        "replicas": n,
        "p95 ms": quantile(0.95),
        "error %": 100 * (failed + dropped) / total if total else 0.0,
        "success/s": success / horizon,
        "peak queued": peak,
        "p50 ms": quantile(0.5),
        "p99 ms": quantile(0.99),
        "busy %": 100 * busy / (n * horizon),
        "recovery s": first - s.recover_s if first is not None and not healthy and s.loss else "—",
        "arrivals": total,
        "successful": success,
        "failed": failed,
        "dropped": dropped,
        "outstanding": outstanding,
        "attempts": attempts,
    }


class Capacity(Plugin):
    model = Cloud
    fixture = "tests/test_cloud.py"
    calibration = "Synthetic, uncalibrated queue with paired seeds"
    assumptions = (
        "One jittered arrival per rate interval. Serialized DB admission, exponential service, earliest free replica.",
        "Loss stops new assignments. Existing work drains. Timeout cancels service. Bounded retries after 25 ms × attempt.",
        "Latency uses completed logical requests only. Errors use all arrivals. Recovery is time to first success submitted after restoration. Utilization uses provisioned seconds.",
    )
    metrics = ("p95 ms", "error %", "busy %", "peak queued")

    def estimate_cost(self, s):
        return f"{(2 * (2 + s.max_extra) + 1) * int(s.rpm * s.horizon_s / 60):,} logical requests across all trials"

    def run(self, s):
        rows = []
        choices = []
        notes = []
        for extra in range(-1, s.max_extra + 1):
            pair = [trial(s, s.seed + i, max(0, extra), extra < 0) for i in range(2)]
            rows.extend(pair)
            miss = [100 * (r["arrivals"] - r["successful"]) / max(1, r["arrivals"]) for r in pair]
            scores = [r["p95 ms"] for r in pair if r["successful"]]
            notes.append(
                f"{pair[0]['scenario']} · incomplete or lost {mean(miss):.3f}% ± {pstdev(miss):.3f} pp (population SD, n=2)"
            )
            if extra >= 0 and len(scores) == 2:
                choices.append((mean(miss), mean(scores), extra))
        metrics = []
        if choices:
            _, _, extra = min(choices)
            hold = trial(s, s.seed + 2, extra)
            hold["scenario"] = "Held out · " + hold["scenario"]
            rows.append(hold)
            notes.insert(
                0,
                f"Best observed under loss · {extra} extra replicas. Minimize incomplete share, then p95, then spares. Exhausted 0–{s.max_extra} spare budget. Last row uses a fresh seed.",
            )
            metrics.append(
                Metric(
                    name="Selected spares",
                    value=extra,
                    unit="replicas",
                    method="Lexicographic comparison of two paired trials. Exclude configurations with no successes.",
                    category="calculated",
                )
            )
        else:
            notes.insert(0, "No rankable mitigation. Check demand and timeout.")
        for k, u, m in [
            ("error %", "%", "(failed + dropped) / arrivals × 100"),
            ("p95 ms", "ms", "Nearest rank over successful requests including retries"),
        ]:
            val = rows[2][k] if rows[2]["arrivals"] else "—"
            metrics.append(
                Metric(
                    name="Loss · " + k,
                    value=val,
                    unit=u,
                    method=m + " · first seed",
                    category="unavailable" if val == "—" else "simulated",
                )
            )
        return Result(
            rows=rows,
            metrics=metrics,
            notes=notes,
            checks=[
                "Request conservation per seed",
                "Attempts ≥ arrivals",
                "Provisioned utilization bounded",
            ],
        )

    def validate_result(self, s, r):
        super().validate_result(s, r)
        for row in r.rows:
            if (
                row["arrivals"]
                != sum(row[k] for k in ("successful", "failed", "dropped", "outstanding"))
                or row["attempts"] < row["arrivals"]
                or not 0 <= row["busy %"] <= 100.000001
            ):
                raise ValueError("Conservation failed")
