"""Package only reviewed Git blobs. No working copy traversal."""

import hashlib
import json
import subprocess
import tomllib
import zipfile
from pathlib import Path

from scripts.architecture import verify
from scripts.evidence.__main__ import INDEX, check, export, git, records
from scripts.print_pack import render


def main():
    check(not git("status", "--porcelain"), "package a clean checkout")
    verify()
    events = records()
    export(events)
    revision = git("rev-parse", "HEAD")
    version = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
    root = Path("dist")
    prefix = "Trylabs-" + version
    source = root / (prefix + ".zip")
    allowed = {
        "AGENTS.md",
        "README.md",
        "CHANGELOG.md",
        "PROJECT_PROGRESS.md",
        "Dockerfile",
        "compose.yaml",
        "run.bat",
        ".dockerignore",
        ".gitignore",
        ".gitattributes",
        "package.json",
        "package-lock.json",
        "uv.lock",
        "tsconfig.json",
        "pyproject.toml",
        "try_labs",
        "contracts",
        "web",
        "fixtures",
        "tests",
        "docs",
        "scripts",
        "evidence-pack",
        ".github",
    }
    paths = git("ls-files").splitlines()
    for name in paths:
        check(name.split("/")[0] in allowed and not Path(name).is_symlink(), name)
    subprocess.run(
        ["git", "archive", "--format=zip", f"--prefix={prefix}/", "-o", str(source), revision],
        check=True,
    )
    with zipfile.ZipFile(source) as archive:
        check(not archive.testzip(), "corrupt archive")
        check(
            {n.split("/", 1)[1] for n in archive.namelist() if not n.endswith("/")} == set(paths),
            "unexpected package contents",
        )
    py = tomllib.loads(Path("uv.lock").read_text())
    npm = json.loads(Path("package-lock.json").read_text())
    inventory = {
        "python": [[x["name"], x["version"]] for x in py["package"]],
        "npm": [[k, v["version"]] for k, v in npm["packages"].items()],
    }
    manifest = {
        "revision": revision,
        "version": version,
        "cutoff": events[-1]["timestamp_utc"],
        "dependencies": inventory,
        "native_team": {"language": "Blood", "version": "0.0.30", "engine": "team-1.0.0"},
        "native_planner": {
            "language": "Blood",
            "version": "0.0.30",
            "build": "scripts/build_agent.py",
        },
        "commits": git("log", "--format=%H %s").splitlines(),
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    (root / INDEX.name).write_bytes(INDEX.read_bytes())
    pdf = root / "CODEX_EVIDENCE_PACK.pdf"
    render(pdf)
    files = [source, root / "evidence.zip", root / "manifest.json", root / INDEX.name, pdf]
    (root / "SHA256SUMS").write_text(
        "".join(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n" for p in files),
        encoding="utf8",
    )
    print(source, revision)


if __name__ == "__main__":
    main()
