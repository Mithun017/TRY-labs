"""Explicit private capture only. Never read session history."""

import json
import shutil
import subprocess
import sys
import uuid

from scripts.evidence.__main__ import D, utc


def keep(row):
    if row.get("hook_event_name") in ("UserPromptSubmit", "PostToolUse", "Stop"):
        return {
            k: row[k]
            for k in (
                "hook_event_name",
                "turn_id",
                "prompt",
                "last_assistant_message",
                "tool_name",
                "success",
            )
            if k in row
        }
    if row.get("type") == "turn.completed":
        return {"usage": row.get("usage")}
    item = row.get("item", {})
    if item.get("type") == "agent_message":
        return {"message": item.get("text")}


def main():
    D.mkdir(exist_ok=True, mode=0o700)
    with (D / (uuid.uuid4().hex + ".jsonl")).open("x", encoding="utf8") as f:

        def append(row):
            if row:
                print(json.dumps(dict(row, captured_at=utc())), file=f, flush=True)

        if sys.argv[1:] == ["hook"]:
            append(keep(json.load(sys.stdin)))
            print("{}")
            return
        if sys.argv[1:] != ["exec"]:
            raise SystemExit("hook or exec")
        prompt = sys.stdin.buffer.read()
        append({"prompt": prompt.decode()})
        p = subprocess.Popen(
            [shutil.which("codex"), "exec", "--json", "-"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        data, _ = p.communicate(prompt)
        for line in data.splitlines():
            try:
                append(keep(json.loads(line)))
            except ValueError:
                pass
        sys.stdout.buffer.write(data)
        raise SystemExit(p.returncode)


if __name__ == "__main__":
    main()
