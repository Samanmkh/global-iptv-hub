"""Losslessly archive the Live TV health database below GitHub's file-size limit."""
from __future__ import annotations

import argparse
import gzip
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data/health.sqlite"
ARCHIVE = ROOT / "data/health.sqlite.gz"
MAX_ARCHIVE_BYTES = 90 * 1024 * 1024


def check_database(path: Path) -> None:
    with sqlite3.connect(path) as db:
        result = db.execute("PRAGMA quick_check").fetchone()
    if not result or result[0] != "ok":
        raise RuntimeError(f"SQLite integrity check failed for {path.name}: {result}")


def restore() -> str:
    if DATABASE.exists():
        check_database(DATABASE)
        return "existing database retained"
    if not ARCHIVE.exists():
        raise FileNotFoundError("Neither data/health.sqlite nor data/health.sqlite.gz exists")
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="health-restore-", suffix=".sqlite", dir=DATABASE.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        with gzip.open(ARCHIVE, "rb") as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target)
        check_database(temporary)
        os.replace(temporary, DATABASE)
    finally:
        temporary.unlink(missing_ok=True)
    return "health database restored from compressed archive"


def pack() -> str:
    if not DATABASE.exists():
        raise FileNotFoundError("Live TV health database is missing; refusing to replace its archive")
    with sqlite3.connect(DATABASE) as db:
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("VACUUM")
    check_database(DATABASE)
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="health-archive-", suffix=".gz", dir=ARCHIVE.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        with DATABASE.open("rb") as source, temporary.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as target:
                shutil.copyfileobj(source, target)
        size = temporary.stat().st_size
        if size > MAX_ARCHIVE_BYTES:
            raise RuntimeError(
                f"Compressed health database is {size} bytes; safety limit is {MAX_ARCHIVE_BYTES}. "
                "Original database was retained."
            )
        fd, verify_name = tempfile.mkstemp(prefix="health-verify-", suffix=".sqlite", dir=DATABASE.parent)
        os.close(fd)
        verified = Path(verify_name)
        try:
            with gzip.open(temporary, "rb") as source, verified.open("wb") as target:
                shutil.copyfileobj(source, target)
            check_database(verified)
        finally:
            verified.unlink(missing_ok=True)
        os.replace(temporary, ARCHIVE)
        DATABASE.unlink()
        for sidecar in (Path(str(DATABASE) + "-wal"), Path(str(DATABASE) + "-shm")):
            sidecar.unlink(missing_ok=True)
    finally:
        temporary.unlink(missing_ok=True)
    return f"health history archived losslessly ({size} bytes); uncompressed database removed from Git worktree"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("restore", "pack"))
    command = parser.parse_args().command
    print(restore() if command == "restore" else pack())


if __name__ == "__main__":
    main()
