"""Never overwrite an existing backup or live database."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from try_labs.store import database


def copy(source, target):
    if not source.is_file():
        raise FileNotFoundError(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source)) as src:
        if (
            src.execute("pragma integrity_check").fetchone()[0] != "ok"
            or src.execute("pragma user_version").fetchone()[0] != 1
        ):
            raise ValueError("Invalid or unsupported database")
        target.touch(exist_ok=False)
        with closing(sqlite3.connect(target)) as dest:
            src.backup(dest)
            if dest.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise ValueError("Restore failed")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("path", type=Path)
    a.add_argument("--restore", action="store_true")
    opt = a.parse_args()
    copy(opt.path, database()) if opt.restore else copy(database(), opt.path)
