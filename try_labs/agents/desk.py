"""SQLite and catalog adapters for native Blood decisions."""

import json
import re
import sqlite3
import threading
import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from try_labs import store
from try_labs.agents.transport import Offline, core, frame, initial, wire
from try_labs.contracts import Strict
from try_labs.graph import Graph, Node, interpret, models
from try_labs.lab.catalog import scale
from try_labs.registry import Prompt

router = APIRouter(prefix="/api/v1/team")


class Command(Strict):
    version: Literal[1] = 1
    command_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    type: Literal[
        "submit",
        "area",
        "volume",
        "review",
        "retry",
        "cancel",
        "grant",
        "reparent",
        "fold",
        "transfer",
        "archive",
        "propose",
        "approve",
        "reject",
        "budget",
        "pause",
        "clarify",
    ]
    expected_revision: int = Field(ge=0, le=1000000)
    member: int = Field(0, ge=0, le=64)
    boss: int = Field(0, ge=0, le=64)
    index: int = Field(0, ge=0, le=16)
    body: str = Field("", max_length=1800)
    digest: str = Field("", max_length=64)
    source_revision: int = Field(0, ge=0, le=1000000)
    spec: Graph | None = None


def init():
    with store.transaction(True) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS team_v1(
          owner TEXT NOT NULL,seq INTEGER NOT NULL,key TEXT NOT NULL,hash TEXT NOT NULL,
          action TEXT NOT NULL,stamp INTEGER NOT NULL,elapsed REAL NOT NULL,snapshot TEXT NOT NULL,
          PRIMARY KEY(owner,seq), UNIQUE(owner,key));
        CREATE TABLE IF NOT EXISTS team_outbox(
          owner TEXT PRIMARY KEY, seq INTEGER NOT NULL, effect TEXT NOT NULL, token TEXT NOT NULL);
        """)


def clock():
    return time.time_ns() // 1000000


def latest(db, owner, seq=0):
    row = db.execute(
        "SELECT * FROM team_v1 WHERE owner=? AND (?=0 OR seq=?) ORDER BY seq DESC LIMIT 1",
        (owner, seq, seq),
    ).fetchone()
    if row is None:
        if seq:
            raise LookupError("Unknown team revision")
        return {"state": initial(), "spec": None, "artifacts": {}, "question": ""}
    return json.loads(row["snapshot"])


def adapter(snapshot, i):
    graph = Graph.model_validate(snapshot["spec"])
    orders = snapshot["state"]["orders"]
    n = graph.nodes[orders[i]["node"]]
    first = graph.nodes[orders[0]["node"]]
    model = models[n.model]
    inputs = dict(n.values)
    for w in graph.wires:
        if w.target == n.id:
            source = snapshot["artifacts"][w.source]
            inputs[w.port] = source["outputs"][w.output] * scale(
                source["units"][w.output], model.inputs[w.port]["unit"]
            )
    out, rows, notes = model.calculate(inputs, graph.seed)
    if (
        n.model == "memory"
        and snapshot["state"]["orders"][i]["deps"] == 1
        and first.model == "weights"
    ):
        # Independently evaluate each laptop using exactly the chosen upstream workload.
        from try_labs.plugins.hardware import Hardware, Memory

        source = snapshot["artifacts"][first.id]
        w = source["inputs"]
        hardware = Hardware(
            target_gb=inputs["target"],
            parameters_b=w["billions"],
            bits=w["bits"],
            context=w["context"],
            layers=w["layers"],
            kv_heads=w["heads"],
            head_dim=w["width"],
            runtime_gib=w["overhead"],
        )
        result = Memory().run(hardware)
        rows = result.rows
        inputs["working GiB"] = source["outputs"]["working"]
        notes = result.notes
        method = "Workload per laptop with OS reserve. No pooled capacity."
    else:
        method = model.formula
    return n.id, {
        "inputs": inputs,
        "outputs": out,
        "units": model.outputs,
        "notes": notes,
        "reference": model.reference,
        "method": method,
        "devices": rows if n.model == "memory" else [],
    }


def inputs(cmd, state):
    spec = cmd.spec
    body = cmd.body
    names = re.findall(r"@([\w-]+)", body)
    mentions = []
    for alias in names:
        ids = [
            i + 1
            for i, m in enumerate(state["team"])
            if m["name"].lower().split()[0] == alias.lower()
        ]
        if len(ids) != 1:
            raise ValueError("Use an unambiguous specialist name")
        if ids[0] not in mentions:
            mentions.append(ids[0])
    if spec is None:
        text = re.sub(r"@[\w-]+", "", body).strip()
        if text.casefold() == "four laptops and ai memory":
            spec = Graph(
                question=text,
                nodes=[Node(id="estimate", model="weights"), Node(id="devices", model="memory")],
                wires=[],
            )
        else:
            spec = interpret(Prompt(question=text))
    if not spec or spec.axes:
        raise ValueError("Choose a supported model or open a single canvas run without a sweep.")
    # Serialize in stable topological order for the native mask protocol.
    nodes = [n for layer in spec.layers() for n in layer]
    # Preserve the native flagship port order even when canvas IDs differ.
    if [n.model for n in spec.nodes] == ["gas", "piston", "inverse"] and len(spec.wires) == 2:
        nodes = spec.nodes
    spec = Graph.model_validate(dict(spec.model_dump(), nodes=nodes))
    pos = {n.id: i for i, n in enumerate(nodes)}
    deps = [0] * len(nodes)
    for w in spec.wires:
        deps[pos[w.target]] |= 1 << pos[w.source]
    facts = []
    if [n.model for n in nodes] == ["gas", "piston", "inverse"] and {
        (pos[w.source], w.output, pos[w.target], w.port) for w in spec.wires
    } == {(0, "pressure", 1, "pressure"), (0, "slope", 2, "slope")}:
        a, b, c = [n.values for n in nodes]
        facts = [a["volume"], a["moles"], a["start"], a["end"], b["area"], c["target"]]
    return spec, {
        "facts": facts,
        "jobs": [n.model for n in nodes],
        "deps": deps,
        "units": [", ".join(models[n.model].outputs.values())[:100] for n in nodes],
        "mentions": mentions,
    }


def persist(db, owner, key, h, op, start, snap, new):
    seq = new["rev"]
    snap["state"] = new
    record = wire(snap)
    if len(record) > 200000:
        raise ValueError("Experiment snapshot too large")
    db.execute(
        "INSERT INTO team_v1 VALUES(?,?,?,?,?,?,?,?)",
        (owner, seq, key, h, op, clock(), (time.perf_counter() - start) * 1000, record),
    )
    db.execute("DELETE FROM team_outbox WHERE owner=?", (owner,))
    if new["intent"]:
        db.execute(
            "INSERT INTO team_outbox VALUES(?,?,?,?)", (owner, seq, new["intent"], f"effect:{seq}")
        )
    return snap


def apply(owner, c):
    start = time.perf_counter()
    h = store.digest(wire(c.model_dump()))
    with store.transaction(True) as db:
        old = db.execute(
            "SELECT hash,snapshot FROM team_v1 WHERE owner=? AND key=?", (owner, c.command_id)
        ).fetchone()
        if old:
            if old["hash"] != h:
                raise HTTPException(409, "Command ID already used")
            return json.loads(old["snapshot"])
        snap = latest(db, owner)
        state = snap["state"]
        rev = state.get("rev", 0)
        if rev != c.expected_revision:
            raise HTTPException(409, "Desk changed. Refresh and retry.")
        if rev >= 3000:
            raise ValueError("Local history limit reached")
        if not rev:
            state = core.call(frame("discover", "init", initial(), 0, clock()))
        kw = {
            "member": c.member,
            "boss": c.boss,
            "body": c.body,
            "index": c.index,
            "digest": c.digest,
        }
        if c.type == "submit":
            spec, extra = inputs(c, state)
            kw.update(extra)
            snap.update(spec=spec.model_dump(), question=c.body or spec.question, artifacts={})
        elif c.type in ("area", "volume") and c.source_revision:
            if state["intent"] or state["status"] == "needs_input":
                raise ValueError("Finish or cancel the active investigation")
            source = latest(db, owner, c.source_revision)
            # Restore historical science only. Current permissions and workspace revision win.
            for field in (
                "gas",
                "facts",
                "series",
                "values",
                "run",
                "orders",
                "verified",
                "check",
                "status",
            ):
                state[field] = source["state"][field]
            snap.update(spec=source["spec"], question=source["question"], artifacts={})
        if c.type == "propose":
            kw["digest"] = store.digest(wire([owner, rev, state["run"], "notebook", c.body]))
        new = core.call(frame(c.type, c.command_id, state, rev, clock(), **kw))
        if c.type in ("area", "volume"):
            nodes = snap["spec"]["nodes"]
            nodes[0]["values"]["volume"] = new["facts"][0]
            nodes[1]["values"]["area"] = new["facts"][4]
            Graph.model_validate(snap["spec"])
        return persist(db, owner, c.command_id, h, c.type, start, snap, new)


def tick():
    with store.transaction() as db:
        row = db.execute("SELECT * FROM team_outbox ORDER BY rowid LIMIT 1").fetchone()
        if not row:
            return False
        owner, seq, op, key = row
        snap = latest(db, owner, seq)
    s = snap["state"]
    i = s["current"]
    attempt = s["orders"][i]["attempt"]
    start = time.perf_counter()
    effect = None
    body = ""
    if (
        op == "adapter"
        and core.call(frame("authorize", key, s, seq, clock(), False, index=i, attempt=attempt))[
            "intent"
        ]
        == "adapter"
    ):
        try:
            effect = adapter(snap, i)
            body = "ok"
        except (ValueError, ArithmeticError, TypeError, KeyError):
            body = "failed"
    with store.transaction(True) as db:
        if not db.execute(
            "SELECT 1 FROM team_outbox WHERE owner=? AND seq=?", (owner, seq)
        ).fetchone():
            return True
        new = core.call(frame(op, key, s, seq, clock(), False, index=i, attempt=attempt, body=body))
        if effect and new["orders"][i]["state"] == "done":
            snap["artifacts"][effect[0]] = effect[1]
        persist(db, owner, key, store.digest(key), op, start, snap, new)
    return True


def pump(stop):
    while not stop.is_set():
        try:
            if not tick():
                stop.wait(0.08)
        except (Offline, ValueError, RuntimeError, sqlite3.OperationalError):
            stop.wait(1)


def start():
    init()
    stop = threading.Event()
    worker = threading.Thread(target=pump, args=(stop,), daemon=True)
    worker.start()

    def close():
        stop.set()
        worker.join(4)
        core.stop()

    return close


@router.get("")
def query(req: Request, after: int = 0, at: int = 0):
    owner = req.state.owner
    with store.transaction() as db:
        db.execute("BEGIN")
        snap = latest(db, owner, at)
        seq = snap["state"].get("rev", 0)
        events = [
            dict(row)
            for row in db.execute(
                "SELECT seq,action,stamp,elapsed,json_extract(snapshot,'$.state.run') AS run,json_extract(snapshot,'$.state.status') AS status,json_extract(snapshot,'$.state.current') AS active,json_extract(snapshot,'$.state.reason') AS reason,json_extract(snapshot,'$.question') AS question FROM team_v1 WHERE owner=? AND seq>? AND seq<=? ORDER BY seq",
                (owner, after, seq),
            )
        ]
    health = "ready"
    try:
        state = snap["state"]
        if at or not seq:
            snap["state"] = core.call(
                frame("replay" if at else "discover", "view", state, seq, clock())
            )
        elif not core.proc or core.proc.poll() is not None:
            core.call(frame("discover", "probe", initial(), 0, clock()))
    except Offline:
        health = "offline"
    return {"snapshot": snap, "events": events, "health": health}


@router.post("")
def command(req: Request, cmd: Command):
    try:
        return apply(req.state.owner, cmd)
    except Offline as exc:
        raise HTTPException(503, str(exc)) from exc
