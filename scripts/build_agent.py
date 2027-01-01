"""Build the trusted Trylabs planner and scientific team. No compiler in the runtime."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

VERSION = "0.0.30"
LINUX = {
    "x86_64": ("x86_64", "634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab"),
    "aarch64": ("arm64", "db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387"),
}
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "try_labs/agents/planner"
SUFFIX = ".exe" if os.name == "nt" else ""


def fetch(root):
    if platform.system() != "Linux" or platform.machine() not in LINUX:
        raise SystemExit("Install Blood 0.0.30 manually on this host. See docs/PLANNER.md.")
    arch, digest = LINUX[platform.machine()]
    file = f"blood-{VERSION}-linux-{arch}.tar.gz"
    url = f"https://github.com/anomalyco/blood/releases/download/v{VERSION}/{file}"
    path = root / file
    with urllib.request.urlopen(url, timeout=90) as source, path.open("wb") as dest:
        shutil.copyfileobj(source, dest)
    with path.open("rb") as archive:
        if hashlib.file_digest(archive, "sha256").hexdigest() != digest:
            raise SystemExit("Compiler archive checksum mismatch")
    with tarfile.open(path) as bundle:
        bundle.extractall(root / "tool", filter="data")
    return next(path for path in (root / "tool").rglob("blood") if path.is_file())


def build(root, download):
    local = Path.home() / ".blood/bin" / ("blood" + SUFFIX)
    compiler = fetch(root) if download else local if local.exists() else shutil.which("blood")
    if not compiler:
        raise SystemExit("Install Blood 0.0.30 first or use --fetch on Linux.")
    env = dict(os.environ, BLOOD_DB=str(root / "store"), BLOOD_CPU="generic", BLOOD_JOBS="2")
    if os.name == "nt":
        llvm = Path(os.environ["ProgramFiles"]) / "LLVM/bin"
        if llvm.is_dir():
            env["PATH"] = str(llvm) + os.pathsep + env["PATH"]

    def run(*args):
        return subprocess.run(
            [compiler, *args], env=env, cwd=package, check=True, text=True, stdout=subprocess.PIPE
        ).stdout

    package = PACKAGE
    version = run("--version")
    if not version.startswith(f"blood {VERSION} "):
        raise SystemExit(f"Expected Blood {VERSION}. Found {version}")
    print(version, flush=True)
    for command in ["check", "lint", "test"]:
        print(run(command), flush=True)
    binary = root / ("planner" + SUFFIX)
    print(run("build", "-o", str(binary)), flush=True)
    smoke = subprocess.run([binary, "0", "1", "1"], capture_output=True, timeout=3, check=True)
    if smoke.stdout.splitlines() != [b"1", b"6"]:
        raise SystemExit("Unexpected native schedule")
    target = PACKAGE.parent / "bin" / binary.name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(binary, target)
    print("Verified gas schedule 1 -> 6 with", target.name)
    package = PACKAGE.parent / "team"
    env["BLOOD_DB"] = str(root / "team-store")
    for command in ["check", "lint", "test"]:
        print(run(command), flush=True)
    binary = root / ("team" + SUFFIX)
    print(run("build", "-o", str(binary)), flush=True)
    probe = {
        "version": 1,
        "id": "build",
        "op": "discover",
        "now": 0,
        "expected": 0,
        "user": True,
        "state": {k: [] for k in ("team", "orders", "values", "facts", "series", "check")},
        "facts": [],
        "jobs": [],
        "deps": [],
        "units": [],
        "mentions": [],
    }
    response = subprocess.run(
        [binary],
        input=json.dumps(probe) + "\n",
        text=True,
        capture_output=True,
        timeout=5,
        check=True,
    )
    reply = json.loads(response.stdout)
    if reply["engine"] != "team-1.0.0" or len(reply["state"]["team"]) != 34:
        raise SystemExit("Team build probe failed")
    shutil.copy2(binary, target.parent / binary.name)
    print("Native team discovery passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch the pinned Linux compiler into a temporary build directory",
    )
    with tempfile.TemporaryDirectory() as directory:
        build(Path(directory), parser.parse_args().fetch)
