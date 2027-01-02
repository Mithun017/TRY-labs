"""Install the release archive in an isolated directory, then run tests and Edge/Chromium."""

import hashlib
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path


def main():
    lines = Path("dist/SHA256SUMS").read_text().splitlines()
    for line in lines:
        expected, name = line.split("  ", 1)
        assert hashlib.sha256((Path("dist") / name).read_bytes()).hexdigest() == expected
    archive = Path("dist") / lines[0].split("  ")[1]
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        z.extractall(tmp)
        folder = Path(tmp) / archive.stem
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("PYTHONPATH", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")
        }
        env["UV_LINK_MODE"] = "copy"
        npm = "npm.cmd" if os.name == "nt" else "npm"
        for args in [
            ["uv", "sync", "--locked", "--python", "3.12"],
            [npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
            [npm, "run", "build"],
            ["uv", "run", "--locked", "python", "-m", "scripts.evidence", "verify"],
            ["uv", "run", "--locked", "pytest", "-q"],
            ["uv", "run", "--locked", "python", "-m", "scripts.e2e"],
            ["uv", "run", "--locked", "python", "-m", "scripts.team_browser"],
            ["uv", "run", "--locked", "python", "-m", "scripts.home_browser"],
            ["uv", "run", "--locked", "python", "-m", "scripts.connections_browser"],
        ]:
            subprocess.run(args, cwd=folder, check=True, env=env)
    print("Fresh archive verified")


if __name__ == "__main__":
    main()
