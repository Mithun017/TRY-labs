"""Live local integration checks with separate synthetic cookie jars."""

import concurrent.futures
import json
import time
from pathlib import Path

import httpx
import pytest

from scripts.e2e import service
from try_labs.agents.transport import BINARY


@pytest.mark.skipif(not BINARY.is_file(), reason="requires compiled Blood Team")
def test_authenticated_team_races(tmp_path):
    with service(tmp_path / "race.sqlite") as url:
        fixture = json.loads(Path("contracts/team/v1/submit.json").read_text())

        def client():
            return httpx.Client(
                base_url=url + "/api/v1", trust_env=False, headers={"X-Try-Labs": "1"}
            )

        with client() as c, client() as outsider:
            assert c.get("/team").json()["health"] == "ready"

            def post(payload):
                return c.post("/team", json=payload)

            with concurrent.futures.ThreadPoolExecutor(2) as e:
                a, b = e.map(post, [fixture, fixture])
            assert a.status_code == b.status_code == 200 and a.json() == b.json()
            assert post(dict(fixture, body="changed")).status_code == 409
            for _ in range(60):
                snap = c.get("/team").json()
                if snap["snapshot"]["state"]["status"] == "completed":
                    break
                time.sleep(0.1)
            state = snap["snapshot"]["state"]
            assert state["verified"] and state["rev"] == 22
            assert [x["seq"] for x in snap["events"]] == list(range(1, 23))
            assert len(c.get("/team?after=19").json()["events"]) == 3
            assert outsider.get("/team?at=22").status_code == 404
            assert outsider.get("/team").json()["events"] == []
            assert (
                c.post("/team", headers={"Origin": "https://example.org"}, json=fixture).status_code
                == 403
            )
            change = {
                "command_id": "proposal",
                "type": "propose",
                "body": "Synthetic test",
                "expected_revision": 22,
            }
            approval = post(change).raise_for_status().json()["state"]
            with concurrent.futures.ThreadPoolExecutor(2) as e:
                rs = list(
                    e.map(
                        post,
                        [
                            {
                                "command_id": k,
                                "type": k,
                                "digest": approval["digest"],
                                "expected_revision": 23,
                            }
                            for k in ("approve", "reject")
                        ],
                    )
                )
            assert sorted(r.status_code for r in rs) == [200, 409]
            assert c.get("/team?at=22").json()["snapshot"]["state"] == state
