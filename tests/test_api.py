import pytest
from fastapi.testclient import TestClient

from try_labs import store, worker
from try_labs.api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "db"))
    with TestClient(app, headers={"x-try-labs": "1"}) as c:
        c.get("/api/v1/capabilities")
        yield c


url = "/api/v1/runs"
data = {"name": "Test", "key": "unique-1", "spec": {"domain": "physics.incline"}}


def test_flow(client):
    c = client
    rid = c.post(url, json=data).json()["id"]
    assert c.post(url, json=data).json()["id"] == rid
    path = url + "/" + rid
    assert TestClient(app).get(path).status_code == 404
    assert worker.work()
    r = c.get(path).json()
    assert r["state"] == "succeeded"
    assert c.get(path + "/events", headers={"Last-Event-ID": "2"}).text.count("data:") == 2
    child = c.post(
        path + "/fork",
        json={"key": "unique-2", "change": {"at_s": 1, "forces": {"mu_static": 0, "mu_kinetic": 0}}},
    ).json()["id"]
    worker.work()
    assert c.get(path).json() == r
    assert (
        c.get(url + "/" + child).json()["result"]["rows"][200]["position_m"]
        > r["result"]["rows"][200]["position_m"]
    )
    assert c.delete(path).status_code == 200
    assert c.get(path).status_code == 404


def test_fencing(client):
    rid = client.post(url, json=data).json()["id"]
    store.claim()
    with store.transaction(True) as db:
        db.execute("update runs set lease=0")
    assert store.claim()[1] == 2
    assert not store.publish(rid, 1, "validating", "stale")
    assert client.post(url + "/" + rid + "/cancel").json()["state"] == "cancelled"
    assert not store.publish(rid, 2, "validating", "cancelled")
    assert client.post(url, json=dict(data, spec={"duration_s": 1000})).status_code == 422


def test_trylabs_identity(client):
    rid = client.post(url, json=data).json()["id"]
    for route in (
        "/",
        "/workspace",
        "/team",
        "/knowledge",
        "/canvas",
        "/library",
        "/review",
        "/settings",
        "/studio/" + rid,
    ):
        page = client.get(route)
        assert page.status_code == 200
        assert 'name="application-name" content="Trylabs"' in page.text
        assert " · Trylabs</title>" in page.text
        assert "chronos" not in page.text.lower() and "kronos" not in page.text.lower()
