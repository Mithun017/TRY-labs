"""Local, reviewed project evidence only. Run from the checkout root."""

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path

P = Path("evidence-pack")
D = Path(".trylabs-private")
INDEX = P / "CODEX_EVIDENCE_PACK.md"
URL = "https://github.com/Mithun017/TRY-labs"
STAGES = ["Understand", "Plan", "Build", "Test", "Review", "Document", "Ship", "Automate"]
FIELDS = [
    "schema_version",
    "event_id",
    "project_session_id",
    "turn_id",
    "task_id",
    "stage",
    "kind",
    "timestamp_utc",
    "started_at",
    "ended_at",
    "duration_ms",
    "source",
    "capture_mode",
    "user_message_ref",
    "assistant_response_ref",
    "sanitized_text",
    "redaction_status",
    "model_requested",
    "model_reported",
    "effort_reported",
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "total_tokens_reported",
    "usage_scope",
    "unknown_reasons",
    "codex_capabilities_used",
    "tools_used",
    "safe_command_summary",
    "files_changed",
    "issue",
    "decision",
    "fix",
    "tests",
    "observed_result",
    "exit_code",
    "artifact_paths",
    "git_branch",
    "commit_shas",
    "pr_url",
    "ci_url",
    "status",
    "limitations",
    "next_step",
    "supersedes",
]
NUM = [
    "duration_ms",
    "input_tokens",
    "cached_input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "total_tokens_reported",
    "exit_code",
]
LIST = ["artifact_paths", "files_changed", "commit_shas", "codex_capabilities_used", "tools_used"]
SECRET = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|Users)/\w|[\w.+-]+@[\w.-]+\.\w+|(?<![a-z0-9])(?:sk-|nvapi-|ghp_|github_pat_)[\w-]{16,}|BEGIN [\w ]*PRIVATE KEY|authorization\s*:\s*bearer\s+\S+|(?:password|api_key)\s*[=:]\s*['\"]?[\w-]{8,})"
)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")  # noqa: UP017


def git(*args):
    return subprocess.check_output(["git", *args], text=True, encoding="utf8").strip()


def dump(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write(path, data, append=False):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as f:
        f.write(data.encode())
        f.flush()
        os.fsync(f.fileno())
    try:
        if append:
            try:
                (os.rename if os.name == "nt" else os.link)(f.name, path)
            except FileExistsError:
                check(path.read_bytes() == data.encode(), "duplicate ID")
        else:
            os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def scan(s):
    check(not SECRET.search(s), "potential private content")


def schema():
    props = {k: {"type": ["string", "null"]} for k in FIELDS}
    for k in NUM:
        props[k] = {"type": ["integer", "null"]}
    for k in LIST:
        props[k] = {"type": "array", "items": {"type": "string"}}
    props.update(
        unknown_reasons={"type": "object"},
        stage={"enum": STAGES},
        schema_version={"const": "1.0"},
        redaction_status={"const": "reviewed"},
        task_id={"pattern": "^CHR-[0-9]{3}$", "type": "string"},
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": FIELDS,
        "properties": props,
        "additionalProperties": False,
    }


def validate(e):
    check(set(e) == set(FIELDS), "wrong keys")
    check(
        e["schema_version"] == "1.0" and e["stage"] in STAGES and e["redaction_status"] == "reviewed",
        "unreviewed or unknown stage/version",
    )
    check(
        re.fullmatch(r"CHR-\d{3}", e["task_id"]) and re.fullmatch("[a-f0-9]{32}", e["event_id"]),
        "bad id",
    )
    check(isinstance(e["unknown_reasons"], dict), "unknowns")
    for k, v in e.items():
        if k in LIST:
            check(isinstance(v, list) and all(type(x) == str for x in v), k)
        elif v is None:
            check(e["unknown_reasons"].get(k), k)
        elif k in NUM:
            check(type(v) == int and (v >= 0 or k == "exit_code"), k)
        elif k != "unknown_reasons":
            check(type(v) == str, k)
    check(
        e["timestamp_utc"].endswith("Z") and datetime.datetime.fromisoformat(e["timestamp_utc"][:-1]),
        "UTC",
    )
    check(
        e["sanitized_text"] and e["status"] in ("open", "summary", "verified", "blocked", "closed"),
        "status",
    )
    if e["status"] == "verified":
        check(e["exit_code"] == 0 and e["tests"] and e["observed_result"], "missing test")
    for sha in e["commit_shas"]:
        check(re.fullmatch("[0-9a-f]{40}", sha), "sha")
    for name in e["artifact_paths"]:
        path = Path(name)
        check(
            path.is_file() and path.resolve().is_relative_to((P / "artifacts").resolve()),
            "missing proof",
        )
    scan(dump(e))


def save(e):
    validate(e)
    write(P / "events" / (e["event_id"] + ".json"), dump(e), True)


def event(task, stage, kind, msg, **kw):
    e = dict.fromkeys(FIELDS)
    e.update({k: [] for k in LIST})
    e.update(
        schema_version="1.0",
        event_id=uuid.uuid4().hex,
        project_session_id="try_labs-local",
        task_id=task,
        stage=stage,
        kind=kind,
        timestamp_utc=utc(),
        source="Codex",
        capture_mode="manual summary",
        sanitized_text=msg,
        redaction_status="reviewed",
        git_branch=git("branch", "--show-current"),
        status="summary",
    )
    e.update(kw)
    e["unknown_reasons"] = {k: "not_exposed_or_not_applicable" for k, v in e.items() if v is None}
    return e


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records():
    events = []
    for p in (P / "events").glob("*.json"):
        e = read(p)
        validate(e)
        check(p.stem == e["event_id"], "duplicate or misnamed")
        events.append(e)
    return sorted(events, key=lambda e: (e["timestamp_utc"], e["event_id"]))


def reading_copy(value):
    """Use the current display name in reports without modifying source events."""
    return (
        value.replace("TRY labs", "Trylabs")
        .replace("CHRONOS", "Trylabs")
        .replace(
            "pytest --cov=chronos --cov-branch",
            "pytest with branch coverage (see linked event for original command)",
        )
    )


def generate(events):
    check(events, "no events imported")
    out = {P / "schema/event.json": dump(schema())}
    lines = [
        "# Trylabs · Autonomous Multimodal Counterfactual Simulation Engine",
        f"[Mithun017 · public source]({URL}) · Workshop 19 December 2026 per owner. Personal target before 10 January 2027. Official cutoff and eligibility unverified.",
        f"Manual project evidence through {events[-1]['timestamp_utc']}. Final reply and later CI may follow this cutoff. See [startup and release status]({URL}#readme).",
        "This reading copy uses Trylabs throughout. Linked source events retain historical names and exact commands.",
        "Start the packaged source with docker compose up --build and open http://127.0.0.1:8719. See README for a native launch. Evidence times identify the capture checkpoint, which can follow the activity.",
        "Codex read the brief, designed the boundaries, wrote code and fixtures, ran checks and reviewed changes with the solo participant. Entries summarize visible work. No private reasoning is collected.",
        "## Lifecycle",
        "Stage | Recorded actions | Latest summary\n---|---:|---",
    ]
    seen = set()
    for e in events:
        t = e["task_id"]
        check(
            (P / "tasks" / (t + ".md")).exists()
            and t in Path("docs/TRACEABILITY.md").read_text(encoding="utf8"),
            "unknown task",
        )
        if e["supersedes"]:
            check(e["supersedes"] in seen, "invalid correction")
        seen.add(e["event_id"])
    for s in STAGES:
        subset = [x for x in events if x["stage"] == s]
        summaries = [x for x in subset if x["kind"] == "summary"] or subset
        links = [
            f"- [{x['task_id']}](../events/{x['event_id']}.json) {x['sanitized_text']}"
            for x in subset
        ]
        out[P / f"stages/{s}.md"] = "# " + s + "\n\n" + ("\n".join(links) or "Pending") + "\n"
        lines.append(
            f"[{s}](stages/{s}.md) | {len(links)} | "
            + (summaries[-1]["sanitized_text"] if summaries else "Pending")
        )
    lines += [
        "## Reading the record",
        "The [scientific team](../docs/team/README.md) adds native Blood orchestration, SI calculations and recorded work orders. See CHR-022 through CHR-025 for scope, tests and limitations. Trylabs supports 50 canvas models across 26 subjects alongside the five original editors. See CHR-013 through CHR-016 and [the registry](../docs/LAB_MATRIX.md). The original and corrected mobile layouts appear in the CHR-003 review. CHR-004 records the OCR correction, CHR-005 reconciles requests and CHR-007 covers recovery. Later branding checks use CHR-011. Historical records retain the original names.",
        "Stage counts include task openings and checkpoints. The event log is a partial record of visible activity. Exact per-message telemetry was unavailable. The latest tagged archive contains the authoritative revision and checksums in the companion manifest.",
        "## Model and usage coverage",
        "Desktop session, codex-cli 0.146.0 detected separately. Requested model, effort, exact message times and account costs unavailable unless recorded. Only independent per-turn counts enter totals. Cached and reasoning counts stay separate.",
    ]
    for k in ["model_reported", "effort_reported", *NUM[1:-1]]:
        known = {
            x["turn_id"]: x[k]
            for x in events
            if x[k] is not None and (k not in NUM or (x["turn_id"] and x["usage_scope"] == "turn"))
        }
        lines.append(
            f"- {k} · {(sum(known.values()) if k in NUM else sorted(set(known.values()))) if known else 'unknown'} · {len(known)} keyed values across {len(events)} records"
        )
    lines += ["## Chronology, verification and corrections"]
    for x in events:
        t = x["task_id"]
        lines += [
            "",
            f"### [{t}](tasks/{t}.md) · {x['stage']} · [{x['timestamp_utc']}](events/{x['event_id']}.json)",
            "",
            x["sanitized_text"],
        ]
        lines.extend(
            str(x[k])
            for k in (
                "issue",
                "fix",
                "tests",
                "observed_result",
                "limitations",
                "ci_url",
                "next_step",
            )
            if x[k]
        )
        label = "Checkpoint revision" if x["kind"] in ("start", "finish") else "Related revision"
        lines.extend(f"{label} [{h[:9]}]({URL}/commit/{h})" for h in x["commit_shas"])
        lines.extend(f"[Proof]({Path(p).relative_to(P).as_posix()})" for p in x["artifact_paths"])
    lines += [
        "",
        "## Reproduce",
        "Run python -m scripts.evidence verify from the source tree. Use git log --grep=CHR-003 for the incline history. The export adds the final Git map. Reviews here are self-review unless specified. A recorded local pass does not establish remote CI.",
    ]
    out[INDEX] = "\n".join(lines) + "\n"
    return {p: reading_copy(v) if p.suffix == ".md" else v for p, v in out.items()}


def history():
    return git("log", "--format=%H %s")


def verify(events):
    for p, v in generate(events).items():
        check(p.read_text(encoding="utf8") == v, f"stale {p}")
    for p in P.rglob("*"):
        check(not p.is_symlink(), "link")
        if p.is_file() and p.suffix in (".md", ".json", ".txt"):
            scan(p.read_text(encoding="utf8"))


def export(events):
    verify(events)
    files = {"history.txt": history().encode()}
    scan(files["history.txt"].decode())
    paths = set(generate(events)) | {P / "README.md"}
    for x in events:
        paths.update(
            [
                P / f"events/{x['event_id']}.json",
                P / f"tasks/{x['task_id']}.md",
                *map(Path, x["artifact_paths"]),
            ]
        )
    for p in paths:
        check(
            p.suffix in (".md", ".json", ".png", ".txt") and p.resolve().is_relative_to(P.resolve()),
            "invalid export",
        )
        files[p.relative_to(P).as_posix()] = p.read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(v).hexdigest()}  {k}\n" for k, v in sorted(files.items())
    ).encode()
    Path("dist").mkdir(exist_ok=True)
    with zipfile.ZipFile("dist/evidence.zip", "w", 8) as z:
        for k, v in sorted(files.items()):
            z.writestr(k, v)


def main():
    a = argparse.ArgumentParser()
    a.add_argument(
        "op", choices=["start", "finish", "import", "record", "sync-git", "build", "verify", "export"]
    )
    for name in ("task", "stage", "source", "input", "format"):
        a.add_argument("--" + name)
    args = a.parse_args()
    op = args.op
    events = records()
    if op in ("import", "record"):
        data = read(Path(args.source or args.input))
        for e in data if isinstance(data, list) else [data]:
            if op == "record":
                check(args.task == e["task_id"], "wrong task")
            save(e)
    elif op in ("start", "finish"):
        t = args.task
        check(re.fullmatch(r"CHR-\d{3}", t), "task")
        prior = [e for e in events if e["task_id"] == t]
        start = op == "start"
        if not start:
            check(prior and prior[0]["kind"] == "start", "no start")
        now = utc()
        rev = git("rev-parse", "HEAD")
        e = event(
            t,
            args.stage or prior[-1]["stage"],
            op,
            "Opened against the current architecture and task matrix."
            if start
            else "Checkpoint recorded. See associated test events for scope.",
            started_at=now if start else prior[0]["started_at"],
            ended_at=None if start else now,
            status="open" if start else "closed",
            commit_shas=[rev],
        )
        write(
            P / f"tasks/{t}.md",
            f"# {t} · {e['stage']}\n\n{now} {op} at {rev}. See [matrix](https://github.com/Mithun017/TRY-labs/blob/main/docs/TRACEABILITY.md) for boundaries, dependencies and acceptance.\n"
            if not prior
            else (P / f"tasks/{t}.md").read_text(encoding="utf8") + f"\n{now} {op} at {rev}.\n",
        )
        save(e)
    elif op == "sync-git":
        h = history()
        write(
            D / "coverage.json",
            dump(
                {
                    "unknown_usage": sum(e["input_tokens"] is None for e in events),
                    "missing_pairs": [
                        e["event_id"]
                        for e in events
                        if not (e["user_message_ref"] and e["assistant_response_ref"])
                    ],
                    "unlinked": [
                        l for l in h.splitlines() if not any(e["task_id"] in l for e in events)
                    ],
                    "pending_review": [p.name for p in D.glob("*.jsonl")],
                    "unsupported": "automatic desktop capture without trusted hooks",
                }
            ),
        )
    elif op == "build":
        for p, s in generate(events).items():
            write(p, s)
    elif op == "verify":
        verify(events)
    else:
        check(args.format == "zip", "format")
        export(events)
    print(op, "OK", len(records()), "events")


if __name__ == "__main__":
    main()
