import httpx
import pytest
from fastapi.testclient import TestClient

from try_labs import connections
from try_labs.api import app

route = "/api/v1/connections"
question = "How does pressure change?"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "db"))
    monkeypatch.setattr(connections, "pool", {})
    with TestClient(app, headers={"X-Try-Labs": "1"}) as c:
        c.get(route)
        yield c


def add(c, name, index=0, cap=None):
    key = f"synthetic-key-{index}"
    res = c.post(route, json={"provider": name, "model": "demo", "key": key, "cap": cap})
    assert key not in res.text
    res.raise_for_status()
    return res.json()["keys"][-1]["id"]


def ask(c, ids, test=False):
    return c.post(route + "/ask", json={"route": ids, "test": test, "question": question})


def success():
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": "Heat a gas"}}], "usage": {"total_tokens": 38}},
        headers={
            "x-ratelimit-remaining-requests": "12",
            "x-ratelimit-limit-requests": "100",
            "x-ratelimit-remaining-tokens": "310",
        },
    )


@pytest.mark.parametrize("code", [401, 402, 403, 408, 429, 500, 503])
def test_fallback_and_usage(client, monkeypatch, code):
    ids = [add(client, "grok"), add(client, "gemini", 1, cap=1), add(client, "nvidia", 2)]
    seen = []

    def reply(url, **kw):
        assert kw["trust_env"] is False and kw["follow_redirects"] is False
        assert kw["headers"]["Authorization"] == "Bearer synthetic-key-" + str(len(seen))
        assert kw["json"]["messages"][-1]["content"] == question
        seen.append(url)
        if len(seen) == 1:
            return httpx.Response(code, text="synthetic-key-0", headers={"retry-after": "30"})
        return success()

    monkeypatch.setattr(httpx, "post", reply)
    res = ask(client, ids)
    assert res.json()["text"] == "Heat a gas"
    assert "synthetic" not in res.text
    a, b, c = client.get(route).json()["keys"]
    assert a["state"] == ("Paused" if code in (401, 403) else "Cooling down")
    assert b["tokens"] == 38 and b["successes"] == 1 and b["state"] == "Cap reached"
    assert b["window"]["remaining_requests"] == 12 and b["window"]["remaining_tokens"] == 310
    assert not c["attempts"]
    assert (
        ask(client, [i["id"] for i in (a, b, c) if i["state"] != "Paused"]).json()["text"]
        == "Heat a gas"
    )
    assert seen == [
        connections.catalog[p][1] + "/chat/completions" for p in ("grok", "gemini", "nvidia")
    ]


def test_owner_and_competing_requests(client, monkeypatch):
    a = add(client, "openai")
    b = add(client, "openai", 1)
    x = TestClient(app, headers={"X-Try-Labs": "1"})
    assert x.get(route).json()["keys"] == []
    assert x.post(route + "/change", json={"id": a, "action": "remove"}).status_code == 404
    assert ask(x, [a]).status_code == 422
    assert (
        client.post(route + "/change", json={"id": b, "action": "first"}).json()["keys"][0]["id"] == b
    )
    assert ask(client, [a, b]).status_code == 422

    def reply(*args, **kwargs):
        assert ask(client, [b, a]).status_code == 422
        raise httpx.ReadTimeout("synthetic-key-1")

    monkeypatch.setattr(httpx, "post", reply)
    r = ask(client, [b], True)
    assert "synthetic" not in r.text and r.json()["text"] is None
    assert client.get(route).json()["keys"][1]["attempts"] == 0
    assert client.post(route + "/change", json={"id": a, "action": "remove"}).is_success
    assert len(client.get(route).json()["keys"]) == 1


def test_reject_unknown_and_secrets(client, monkeypatch):
    payload = {"provider": "groq", "model": "demo", "key": "synthetic-key-0"}
    for data in (
        {"provider": "https://example.com"},
        {"model": "bad value"},
        {"key": "bad\nvalue"},
        {"unexpected": "synthetic-key-0"},
    ):
        r = client.post(route, json=payload | data)
        assert r.status_code == 422 and "synthetic" not in r.text
    a = add(client, "groq")
    assert client.post(route, json=payload).status_code == 422
    b = add(client, "deepseek", 1)

    def reply(*args, **kwargs):
        return httpx.Response(
            200, json={"choices": [{"message": {"content": kwargs["headers"]["Authorization"]}}]}
        )

    monkeypatch.setattr(httpx, "post", reply)
    r = ask(client, [a, b])
    assert "synthetic" not in r.text and r.json()["text"] is None


def test_policy_rejection_stops_chain(client, monkeypatch):
    ids = [add(client, "gemini"), add(client, "grok", 1)]
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(400))
    assert len(ask(client, ids).json()["trail"]) == 1
