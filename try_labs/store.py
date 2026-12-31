import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path


def now():
    return datetime.now(UTC).isoformat()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def database():
    return Path(os.getenv("TRY_LABS_DB", "data/local.sqlite"))


@contextmanager
def transaction(write=False):
    db = sqlite3.connect(database(), timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    finally:
        db.close()


def init():
    database().parent.mkdir(exist_ok=True, parents=True)
    with transaction(True) as db:
        if db.execute("pragma user_version").fetchone()[0] > 1:
            raise RuntimeError("Unsupported database version")
        db.executescript("""
        create table if not exists runs(
          id text primary key, owner text not null, name text not null, created text not null,
          spec text not null, digest text not null, parent text references runs(id) on delete set null,
          state text not null check(state in ('queued','running','validating','succeeded','failed','cancelled')),
          result text, request_key text not null, archived integer default 0,
          attempt integer default 0, lease real default 0, version integer default 1, unique(owner,request_key));
        create index if not exists library on runs(owner,created);
        create index if not exists jobs on runs(state,lease);
        create table if not exists events(
          run text references runs(id) on delete cascade, seq integer, created text, state text, detail text,
          primary key(run,seq));
        create table if not exists heartbeat(id integer primary key, seen real);
        pragma user_version=1;
        """)


def log(db, rid, state, detail):
    db.execute(
        "insert into events select ?,coalesce(max(seq),0)+1,?,?,? from events where run=?",
        (rid, now(), state, detail, rid),
    )
    db.execute("update runs set state=? where id=?", (state, rid))


def owned(db, owner, rid):
    r = db.execute("select * from runs where owner=? and id=?", (owner, rid)).fetchone()
    if not r:
        raise LookupError("Run unavailable in this workspace")
    return r


def enqueue(owner, name, key, s, parent=None):
    raw = json.dumps(s.model_dump(), sort_keys=True, allow_nan=False)
    with transaction(True) as db:
        if parent:
            owned(db, owner, parent)
        old = db.execute(
            "select * from runs where owner=? and request_key=?", (owner, key)
        ).fetchone()
        if old:
            if old["digest"] != digest(raw) or old["parent"] != parent:
                raise ValueError("Key already used for a different run")
            return old["id"]
        if db.execute("select count(*) from runs where owner=?", (owner,)).fetchone()[0] >= 100:
            raise ValueError("Delete a run before creating another (100 saved)")
        if db.execute("select count(*) from runs where state='queued'").fetchone()[0] >= 10:
            raise ValueError("Queue full. Retry shortly")
        rid = uuid.uuid4().hex
        db.execute(
            "insert into runs(id,owner,name,created,spec,digest,parent,state,request_key) values(?,?,?,?,?,?,?,'queued',?)",
            (rid, owner, name, now(), raw, digest(raw), parent, key),
        )
        log(db, rid, "queued", f"Validated CES 1.0 · {s.engine} · frozen inputs")
        return rid


def claim():
    with transaction(True) as db:
        t = time.time()
        db.execute("insert or replace into heartbeat values(1,?)", (t,))
        r = db.execute(
            "select * from runs where state in ('queued','running','validating') and lease<=? order by created limit 1",
            (t,),
        ).fetchone()
        if not r:
            return
        rid = r["id"]
        if r["attempt"] >= 3:
            log(db, rid, "failed", "Lease expired three times. Review inputs and retry.")
            return
        db.execute("update runs set attempt=attempt+1,lease=? where id=?", (t + 90, rid))
        log(db, rid, "running", f"CPU simulation · attempt {r['attempt'] + 1}")
        return rid, r["attempt"] + 1, r["spec"]


def publish(rid, attempt, state, detail, result=None):
    with transaction(True) as db:
        r = db.execute(
            "select * from runs where id=? and attempt=? and lease>?", (rid, attempt, time.time())
        ).fetchone()
        if not r or state not in {
            "running": ["validating", "failed"],
            "validating": ["succeeded", "failed"],
        }.get(r["state"], []):
            return False
        log(db, rid, state, detail)
        if result is not None:
            db.execute(
                "update runs set result=? where id=?", (json.dumps(result, allow_nan=False), rid)
            )
        return True
