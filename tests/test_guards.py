import pytest
from fastapi.testclient import TestClient

from try_labs import store, worker
from try_labs.api import app
from try_labs.plugins.cloud import Cloud
from try_labs.registry import adapter


def test_wire(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "db"))
    with TestClient(app, headers={"x-try-labs": "1"}) as c:
        for path in ["/", "/review", "/library", "/settings"]:
            assert c.get(path).status_code == 200
        assert c.post("/api/v1/validate", json={}).status_code == 422
        assert (
            c.post(
                "/api/v1/validate", json={"domain": "cloud.queue", "schema_version": "2.0"}
            ).status_code
            == 422
        )
        assert c.post("/api/v1/validate", content=b"a" * 100001).status_code == 413
        assert (
            c.post("/api/v1/runs", json={}, headers={"origin": "https://invalid.example"}).status_code
            == 403
        )
        assert c.get("/studio/unowned").status_code == 404
        assert (
            c.post("/api/v1/runs", json={"key": "anything", "name": "name", "spec": {}}).status_code
            == 422
        )
        assert TestClient(app).post("/api/v1/runs", json={}).status_code == 403
    monkeypatch.setenv("TRY_LABS_MODE", "hosted")
    with pytest.raises(RuntimeError), TestClient(app):
        pass


def test_real_child_cancel(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "db"))
    store.init()
    rid = store.enqueue("owner", "request", "one", Cloud(rpm=100000))
    job = store.claim()
    with store.transaction(True) as db:
        store.log(db, rid, "cancelled", "test")
    assert worker.compute(*job) is None


def test_queue_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "db"))
    store.init()
    s = adapter.validate_python({"domain": "physics.incline"})
    for i in range(10):
        store.enqueue("owner", "run", str(i), s)
    with pytest.raises(ValueError):
        store.enqueue("owner", "run", "more", s)
