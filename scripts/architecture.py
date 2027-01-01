import ast
import re
import sys
from pathlib import Path

from scripts.evidence.__main__ import check, git, records, scan


def verify():
    arch = Path("docs/ARCHITECTURE.md").read_text(encoding="utf8")
    for i in range(1, 13):
        check(re.search(rf"\bA{i}\b", arch), f"A{i}")
    matrix = Path("docs/TRACEABILITY.md").read_text(encoding="utf8")
    for item in records():
        check(item["task_id"] in matrix, "unmapped task")
    for key in re.findall(r"CHR-\d{3}", git("log", "--format=%s")):
        check(key in matrix, key)
    views = Path("docs/architecture/views.md").read_text(encoding="utf8")
    groups = re.findall(r"\x60{3}mermaid\n(.*?)\n\x60{3}", views, re.DOTALL)
    check(len(groups) >= 8, "diagram count")
    for group in groups:
        lines = group.splitlines()
        check(
            lines[0] == "flowchart LR" and all(re.fullmatch(r"\w+( --> \w+)+", s) for s in lines[1:]),
            "diagram grammar",
        )
    for f in Path("try_labs/plugins").glob("*.py"):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                check(
                    node.module
                    in {
                        "try_labs.contracts",
                        "math",
                        "statistics",
                        "random",
                        "heapq",
                        "pydantic",
                        "typing",
                    },
                    f,
                )
            if isinstance(node, ast.Import):
                check({n.name for n in node.names} <= {"math", "csv", "re"}, f)
    for name in git("ls-files").splitlines():
        check(
            not any(
                x in name.split("/")
                for x in [
                    ".trylabs-private",
                    ".chronos-private",
                    "data",
                    ".env",
                    ".venv",
                    "node_modules",
                ]
            ),
            name,
        )
        if name.endswith(".woff2"):
            font = Path(name)
            raw = font.read_bytes()
            check(
                font.parent == Path("web/assets/fonts")
                and 48 <= len(raw) < 1000000
                and raw.startswith(b"wOF2")
                and int.from_bytes(raw[8:12], "big") == len(raw),
                name,
            )
            continue
        if not name.endswith(".png"):
            scan(Path(name).read_text(encoding="utf8"))
    print("Architecture references, plugin imports and tracked text OK")


if __name__ == "__main__":
    check(sys.argv[1:] == ["check"], "use check")
    verify()
