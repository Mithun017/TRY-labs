import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

import httpx

from scripts.e2e import service


def main():
    samples = 30
    start = time.perf_counter()
    with (
        tempfile.TemporaryDirectory() as tmp,
        service(Path(tmp) / "bench.sqlite") as url,
        httpx.Client(base_url=url, headers={"X-Try-Labs": "1"}, trust_env=False) as c,
    ):
        cold = time.perf_counter() - start
        c.get("/api/v1/capabilities").raise_for_status()
        times = {"read": [], "ack": []}
        path = "/api/v1/runs"
        for i in range(samples + 1):
            a = time.perf_counter()
            c.get(path).raise_for_status()
            b = time.perf_counter()
            response = c.post(
                path,
                json={
                    "name": "fixture",
                    "spec": {"domain": "physics.incline"},
                    "key": f"benchmark-{i}",
                },
            )
            response.raise_for_status()
            d = time.perf_counter()
            c.post(path + "/" + response.json()["id"] + "/cancel").raise_for_status()
            if i:
                times["read"].append((b - a) * 1000)
                times["ack"].append((d - b) * 1000)
        print(
            json.dumps(
                {
                    "platform": platform.system(),
                    "cpu": platform.processor(),
                    "python": platform.python_version(),
                    "cold_s": round(cold, 3),
                    "n": samples,
                    "concurrency": 1,
                    "p95_ms": {
                        k: round(statistics.quantiles(v, n=100, method="inclusive")[94], 3)
                        for k, v in times.items()
                    },
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
