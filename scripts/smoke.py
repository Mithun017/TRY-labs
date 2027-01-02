"""Exercise a synthetic workspace over loopback and verify restart continuity."""

import json
import os
import sys
import time
from pathlib import Path

import httpx


def main():
    root = Path("test-results")
    root.mkdir(exist_ok=True)
    receipt = root / "local-session.json"
    with httpx.Client(
        base_url=f"http://127.0.0.1:{int(os.getenv('TRY_LABS_PORT', '8719'))}",
        trust_env=False,
        headers={"X-Try-Labs": "1"},
    ) as c:
        if "--resume" in sys.argv:
            previous = json.loads(receipt.read_text())
            c.cookies.set("workspace", previous["cookie"])
            for rid, digest in previous["runs"].items():
                r = c.get("/api/v1/runs/" + rid).raise_for_status().json()
                assert r["digest"] == digest and r["state"] == "succeeded"
            print("Restart persistence verified", len(previous["runs"]))
            return
        c.get("/health/ready").raise_for_status()
        for path in [
            "/",
            "/workspace",
            "/team",
            "/knowledge",
            "/canvas",
            "/build/pdf.min.mjs",
            "/library",
            "/settings",
            "/review",
            "/build/main.js",
        ]:
            c.get(path).raise_for_status()
        runs = {}
        for i, m in enumerate(c.get("/api/v1/capabilities").raise_for_status().json()):
            spec = m["defaults"]
            if i == 0:
                spec["baseline"].update(mu_static=0.0, mu_kinetic=0.0)
            payload = {"spec": spec, "name": "Release smoke", "key": f"fixture-{i}"}
            rid = c.post("/api/v1/runs", json=payload).raise_for_status().json()["id"]
            c.get("/studio/" + rid).raise_for_status()
            for _ in range(300):
                r = c.get("/api/v1/runs/" + rid).raise_for_status().json()
                if r["state"] in ("failed", "cancelled", "succeeded"):
                    break
                time.sleep(0.25)
            assert r["state"] == "succeeded", r["events"]
            assert c.post("/api/v1/validate", json=r["spec"]).raise_for_status().json() == spec
            if i == 0:
                assert abs(r["result"]["rows"][200]["position_m"] - 9.81) < 1e-8
            runs[rid] = r["digest"]
            print(m["id"], "OK")
        assert len(runs) == 6
        receipt.write_text(json.dumps({"cookie": c.cookies["workspace"], "runs": runs}))


if __name__ == "__main__":
    main()
