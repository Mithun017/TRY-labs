import asyncio
import json
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Body, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from try_labs import connections, providers, store
from try_labs.agents import desk
from try_labs.contracts import Strict
from try_labs.graph import Graph, models
from try_labs.plugins.physics import Change, Incline
from try_labs.registry import CES, REGISTRY, Prompt, compile_question


@asynccontextmanager
async def life(app):
    if os.getenv("TRY_LABS_MODE", "local") != "local":
        raise RuntimeError("Hosted mode disabled")
    store.init()
    close = desk.start()
    try:
        yield
    finally:
        close()


app = FastAPI(lifespan=life, version="1.1.0", title="Trylabs", docs_url=None, redoc_url=None)
app.include_router(desk.router)
app.include_router(connections.router)
base = "/api/v1"


def problem(status, message, field=None):
    return JSONResponse(
        {
            "code": f"local_{status}",
            "message": message,
            "field": field,
            "correlation_id": secrets.token_hex(8),
            "retryable": status >= 500,
            "recovery": "Check fields or reload the saved run",
        },
        status_code=status,
    )


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    if req.url.path.startswith("/api/v1/connections"):
        return problem(422, "Check connection details and inputs.")
    err = exc.errors()[0]
    return problem(422, err["msg"], ".".join(map(str, err["loc"])))


@app.middleware("http")
async def scope(req: Request, next_call):
    host = req.headers.get("host", "")
    if (
        not re.fullmatch(r"(localhost|127\.0\.0\.1|testserver)(:\d{1,5})?", host)
        or req.headers.get("origin", f"http://{host}") != f"http://{host}"
    ):
        return problem(403, "Loopback only")
    if req.method != "GET":
        if req.headers.get("x-try-labs") != "1":
            return problem(403, "Missing local client header")
        length = req.headers.get("content-length", "0")
        if (
            "transfer-encoding" in req.headers
            or not length.isdigit()
            or int(length) > (960000 if req.url.path == "/api/v1/transcribe" else 100000)
        ):
            return problem(413, "Limit 100 KB")
    token = req.cookies.get("workspace", "")
    fresh = not re.fullmatch("[a-f0-9]{64}", token)
    if fresh:
        token = secrets.token_hex(32)
    req.state.owner = store.digest(token)
    try:
        resp = await next_call(req)
    except LookupError as exc:
        return problem(404, str(exc))
    except ValueError as exc:
        return problem(422, str(exc).splitlines()[0])
    if fresh:
        resp.set_cookie("workspace", token, httponly=True, samesite="strict", max_age=2592000)
    if (
        req.url.path.startswith("/build/")
        and req.url.path.endswith(".mjs")
        and resp.status_code == 200
    ):
        resp.headers["Content-Type"] = "text/javascript"
    resp.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'",
        }
    )
    return resp


@app.get("/health/live")
def live():
    return {"live": True}


@app.get("/health/ready")
def ready():
    with store.transaction() as db:
        row = db.execute("select seen from heartbeat").fetchone()
        if not row or time.time() - row[0] > 95:
            return problem(503, "Start the worker")
    return {"ready": True}


@app.get(base + "/providers")
def provider_status():
    return providers.status()


@app.post(base + "/transcribe")
def transcribe(raw: bytes = Body(media_type="application/octet-stream")):
    return providers.recognize(raw)


@app.post(base + "/suggest")
def suggestion(q: Prompt):
    return providers.suggest(q.question)


@app.get(base + "/labs")
def labs():
    return [m.describe() for m in models.values()]


@app.get(base + "/capabilities")
def capabilities():
    return [p.manifest() for p in REGISTRY.values()]


@app.post(base + "/experiments/compile")
def compile_spec(q: Prompt) -> CES:
    return compile_question(q)


@app.post(base + "/validate")
def validate_import(spec: CES) -> CES:
    return spec


class Submit(Strict):
    name: str = Field(min_length=1, max_length=80)
    key: str = Field(min_length=8, max_length=80)
    spec: CES
    parent: str | None = Field(default=None, pattern="^[a-f0-9]{32}$")


@app.post(base + "/runs", status_code=202)
def submit(req: Request, b: Submit):
    if b.parent:
        parent = load(req, b.parent)
        if (
            not isinstance(b.spec, Graph)
            or parent["spec"]["domain"] != "lab.graph"
            or parent["state"] != "succeeded"
        ):
            raise ValueError("Choose a saved graph to branch")
    return {"id": store.enqueue(req.state.owner, b.name, b.key, b.spec, b.parent)}


@app.get(base + "/runs")
def library(req: Request):
    with store.transaction() as db:
        return [
            dict(r)
            for r in db.execute(
                "select id,name,state,created,parent,archived,version,json_extract(spec,'$.domain') domain from runs where owner=? order by created desc",
                (req.state.owner,),
            )
        ]


def load(req, rid):
    with store.transaction() as db:
        row = dict(store.owned(db, req.state.owner, rid))
        row["events"] = [
            dict(e) for e in db.execute("select * from events where run=? order by seq", (rid,))
        ]
    for k in ("spec", "result"):
        row[k] = json.loads(row[k] or "null")
    for k in ("owner", "request_key", "lease"):
        del row[k]
    return row


@app.get(base + "/runs/{rid}")
def get(req: Request, rid: str):
    return load(req, rid)


@app.get(base + "/runs/{rid}/events")
async def stream(req: Request, rid: str, after: int = 0):
    owner = req.state.owner
    with store.transaction() as db:
        store.owned(db, owner, rid)

    async def gen(seq):
        while not await req.is_disconnected():
            with store.transaction() as db:
                db.execute("BEGIN")
                rows = db.execute(
                    "select * from events where run=? and seq>? order by seq", (rid, seq)
                ).fetchall()
                state = db.execute("select state from runs where id=?", (rid,)).fetchone()
            for r in rows:
                seq = r["seq"]
                yield f"id: {seq}\ndata: {json.dumps(dict(r))}\n\n"
            if not state or state[0] in ("cancelled", "succeeded", "failed"):
                return
            await asyncio.sleep(0.25)

    cursor = int(req.headers.get("last-event-id", after))
    if cursor < 0 or cursor > 2147483647:
        raise ValueError("Invalid event cursor")
    return StreamingResponse(gen(cursor), media_type="text/event-stream")


class Fork(Strict):
    key: str = Field(min_length=8, max_length=80)
    change: Change


@app.post(base + "/runs/{rid}/fork", status_code=202)
def fork(req: Request, rid: str, b: Fork):
    r = load(req, rid)
    if r["state"] != "succeeded" or r["spec"]["domain"] != "physics.incline":
        raise ValueError("Select a successful incline")
    s = Incline.model_validate(r["spec"])
    s.interventions = [e for e in s.interventions if e.at_s < b.change.at_s] + [b.change]
    s = Incline.model_validate(s.model_dump())
    return {"id": store.enqueue(req.state.owner, f"Fork at {b.change.at_s:g} s", b.key, s, rid)}


@app.post(base + "/runs/{rid}/cancel")
def cancel(req: Request, rid: str):
    with store.transaction(True) as db:
        r = store.owned(db, req.state.owner, rid)
        if r["state"] in ("queued", "running", "validating"):
            store.log(db, rid, "cancelled", "User cancelled. Pending writes fenced.")
    return load(req, rid)


class Edit(Strict):
    name: str = Field(min_length=1, max_length=80)
    archived: bool
    version: int


@app.patch(base + "/runs/{rid}")
def edit(req: Request, rid: str, b: Edit):
    with store.transaction(True) as db:
        r = store.owned(db, req.state.owner, rid)
        if b.version != r["version"]:
            return problem(409, "Reload before editing")
        db.execute(
            "update runs set name=?,archived=?,version=version+1 where id=?",
            (b.name, b.archived, rid),
        )
    return {"saved": True}


@app.delete(base + "/runs/{rid}")
def delete(req: Request, rid: str):
    with store.transaction(True) as db:
        store.owned(db, req.state.owner, rid)
        db.execute("delete from runs where id=?", (rid,))
    return {"deleted": True}


def document(page: str, title: str):
    layout = Path("web/layout.html").read_text(encoding="utf8")
    return HTMLResponse(layout.replace("%PAGE%", page).replace("%TITLE%", title))


@app.get("/", include_in_schema=False)
def home_page():
    return document("home", "Home")


@app.get("/workspace", include_in_schema=False)
def workspace_page():
    return document("workspace", "Experiment workspace")


@app.get("/team", include_in_schema=False)
def team_page():
    return document("team", "Scientific team")


@app.get("/canvas", include_in_schema=False)
def canvas_page():
    return document("canvas", "Experiment canvas")


@app.get("/review", include_in_schema=False)
def review_page():
    return document("review", "Review experiment")


@app.get("/library", include_in_schema=False)
def library_page():
    return document("library", "Experiment library")


@app.get("/knowledge", include_in_schema=False)
def knowledge_page():
    return document("knowledge", "Knowledge graph")


@app.get("/settings", include_in_schema=False)
def settings_page():
    return document("settings", "Settings")


@app.get("/studio/{rid}", include_in_schema=False)
def studio_page(req: Request, rid: str):
    with store.transaction() as db:
        store.owned(db, req.state.owner, rid)
    return document("studio", "Simulation studio")


app.mount("/build", StaticFiles(directory="web/build", check_dir=False))
app.mount("/static", StaticFiles(directory="web/assets"))
