import os
import socket
import subprocess
import sys
from pathlib import Path

import uvicorn


def main():
    port = int(os.getenv("PORT", "8765"))
    host = "127.0.0.1" if not Path("/.dockerenv").exists() else "0.0.0.0"
    with socket.socket() as s:
        s.bind((host, port))
    if not Path("web/build/main.js").exists():
        raise SystemExit("Run npm run build first")
    print(f"CHRONOS http://127.0.0.1:{port}", flush=True)
    worker = subprocess.Popen(
        [sys.executable, "-m", "chronos.worker"],
        env={
            k: v
            for k, v in os.environ.items()
            if k.upper() in {"WINDIR", "SYSTEMROOT", "TEMP", "TMP", "LANG", "PATH", "CHRONOS_DB"}
        },
    )
    try:
        uvicorn.run("chronos.api:app", host=host, port=port, access_log=False)
    finally:
        worker.terminate()
        worker.wait()


if __name__ == "__main__":
    main()
