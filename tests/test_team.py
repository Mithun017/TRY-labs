import copy
import uuid

import pytest
from fastapi import HTTPException

from try_labs import store
from try_labs.agents import desk, transport
from try_labs.graph import Graph, Node, models

pytestmark = pytest.mark.skipif(not transport.BINARY.exists(), reason="Build native Blood team first")


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "lab.sqlite"))
    store.init()
    desk.init()
    yield
    transport.core.stop()


def read(owner="a", at=0):
    with store.transaction() as db:
        return desk.latest(db, owner, at)


def send(op, **kw):
    c = desk.Command(
        type=op, expected_revision=read()["state"].get("rev", 0), command_id=uuid.uuid4().hex, **kw
    )
    return desk.apply("a", c)["state"]


def drain():
    for _ in range(100):
        if not desk.tick():
            return read()["state"]
    pytest.fail("No termination")


def gas():
    send(
        "submit",
        body="Heat one mole from 300 K to 450 K at fixed volume. Find pressure, force and the 300 kPa crossing.",
    )
    return drain()


def test_flagship_and_forks():
    a = gas()
    assert a["verified"] and a["values"] == pytest.approx(
        [249433.87854, 374150.81781, 360.817065, 2494.3387854, 3741.5081781, 50], rel=1e-8, abs=1e-6
    )
    assert len(a["series"]) == 31
    send("area", source_revision=a["rev"])
    b = drain()
    assert b["values"][:3] == a["values"][:3]
    assert b["values"][4] == 2 * a["values"][4]
    assert [x["calls"] for x in b["orders"]] == [0, 0, 1, 1, 1]
    send("volume", source_revision=a["rev"])
    c = drain()
    assert c["values"][4] == a["values"][4] / 2
    assert c["values"][1] == a["values"][1] / 2
    assert "outside" in c["reason"]
    assert read(at=a["rev"])["state"] == a
    assert send("review")["verified"]


def test_dispute_and_replay():
    s = gas()
    raw = copy.deepcopy(s)
    raw["orders"][0]["unit"] = "kPa"
    r = transport.core.call(transport.frame("review", "bad", raw, s["rev"], 0))
    assert not r["verified"] and r["status"] == "disputed"
    assert "edge" in r["reason"]
    assert transport.core.call(transport.frame("review", "repair", s, s["rev"], 0))["verified"]
    assert transport.core.call(transport.frame("replay", "r", s, s["rev"], 0)) == s


def test_tree_and_policy():
    c = desk.Command(type="reparent", member=10, boss=4, expected_revision=0, command_id="first")
    s = desk.apply("a", c)
    assert desk.apply("a", c) == s
    assert s["state"]["team"][9]["parent"] == 4
    with pytest.raises(HTTPException):
        desk.apply("a", c.model_copy(update={"boss": 3}))
    with pytest.raises(HTTPException):
        desk.apply("a", c.model_copy(update={"command_id": "second"}))
    with pytest.raises(ValueError):
        send("reparent", member=4, boss=10)
    with pytest.raises(ValueError):
        send("archive", member=4)
    assert send("transfer", member=4)["team"][3]["parent"] == 0
    send("grant", member=10)
    with pytest.raises(ValueError):
        send("submit", body="@Chemistry ideal gas")
    with pytest.raises(ValueError):
        send("submit", body="@Astronomy ideal gas")
    with pytest.raises(LookupError):
        read("b", 1)


def test_revocation_cancel_expire(monkeypatch):
    send("submit", body="ideal gas")
    assert desk.tick()
    assert read()["state"]["orders"][0]["state"] == "sent"
    send("grant", member=10)
    assert drain()["status"] == "failed"
    send("grant", member=10)
    send("retry")
    for _ in range(3):
        desk.tick()
    assert send("cancel")["status"] == "stop_requested"
    assert drain()["status"] == "cancelled"
    send("submit", body="ideal gas")
    desk.tick()
    s = read()["state"]
    with pytest.raises(ValueError):
        transport.core.call(
            transport.frame("accept", "late", s, s["rev"], 1, False, index=0, attempt=2)
        )
    monkeypatch.setattr(desk, "clock", lambda: s["deadline"] + 1)
    assert drain()["status"] == "expired"


def test_approvals(monkeypatch):
    gas()
    s = send("propose", body="Use SI units")
    with pytest.raises(ValueError):
        send("approve", digest="changed")
    assert send("approve", digest=s["digest"])["note"] == "Use SI units"
    with pytest.raises(ValueError):
        send("approve", digest=s["digest"])
    s = send("propose", body="Follow-up")
    send("grant", member=8)
    with pytest.raises(ValueError):
        send("approve", digest=s["digest"])
    monkeypatch.setattr(desk, "clock", lambda: s["expires"] + 1)
    assert send("approve", digest=s["digest"])["decision"] == "expired"


def test_process_loss():
    send("submit", body="ideal gas")
    p = transport.core.proc
    p.kill()
    p.wait()
    with pytest.raises(transport.Offline):
        desk.tick()
    assert read()["state"]["rev"] == 1
    assert drain()["verified"]
    assert not desk.tick()
    with pytest.raises(ValueError):
        send("cancel")


def test_all_models():
    for key, m in models.items():
        s = send("submit", spec=Graph(nodes=[Node(id="a", model=key)], wires=[]))
        assert s["team"][s["orders"][0]["who"] - 1]["name"] == m.subject
        assert drain()["status"] == "completed", key
        assert read()["artifacts"]["a"]["outputs"]
    send("submit", body="queue and network")
    assert drain()["orders"][1]["deps"] == 1


@pytest.mark.parametrize("first", [True, False])
def test_suspended_order_and_workload(first):
    if first:
        send("submit", body="four laptops and AI memory")
        estimate, devices = "estimate", "devices"
    else:
        estimate, devices = "a", "z"
        send(
            "submit",
            spec=Graph(nodes=[Node(id="a", model="weights"), Node(id="z", model="memory")], wires=[]),
        )
    desk.tick()
    s = send("pause")
    assert s["status"] == "needs_input" and not desk.tick()
    send("clarify", body="confirmed")
    result = drain()
    assert result["orders"][1]["deps"] == 1
    assert result["orders"][0]["attempt"] == 1
    a = read()["artifacts"]
    assert a[devices]["inputs"]["working GiB"] == a[estimate]["outputs"]["working"]
    assert [x["status"] for x in a[devices]["devices"]] == [
        "feasible",
        "rejected",
        "feasible",
        "unresolved",
    ]
