import os
import platform
import shutil
import socket
import struct
import sys
from pathlib import Path


def check():
    print("Python", platform.python_version(), platform.machine(), 8 * struct.calcsize("P"), "bit")
    print("Free disk GiB", round(shutil.disk_usage(".").free / 2**30, 1))
    if os.name == "nt":
        import ctypes

        memory = ctypes.c_ulonglong()
        if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(memory)):
            print("Installed RAM GiB", round(memory.value / 2**20, 1))
    elif "SC_PHYS_PAGES" in os.sysconf_names:
        print("RAM GiB", round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30, 1))
    print(
        "Local OCR",
        Path("web/build/ocr/eng.traineddata.gz").is_file(),
        "optional speech cache",
        Path("data/models/vosk-model-small-en-us-0.15").exists(),
    )
    for cmd in ["uv", "node", "npm", "docker"]:
        print(cmd, "available" if shutil.which(cmd) else "missing")
    with socket.socket() as s:
        s.bind(("127.0.0.1", int(os.getenv("PORT", "8719"))))
    if not (3, 12) <= sys.version_info[:2] < (3, 14):
        raise SystemExit("Native service requires Python 3.12 or 3.13")


if __name__ == "__main__":
    check()
