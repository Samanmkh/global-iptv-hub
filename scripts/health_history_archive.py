"""Losslessly archive Live TV health history in GitHub-safe chunks."""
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
PART_PREFIX = ROOT / "data/health.sqlite.gz.part"
PART_BYTES = 80 * 1024 * 1024


def check_database(path: Path) -> None:
    with sqlite3.connect(path) as db:
        result = db.execute("PRAGMA quick_check").fetchone()
    if not result or result[0] != "ok":
        raise RuntimeError(f"SQLite integrity check failed for {path.name}: {result}")


def archive_parts() -> list[Path]:
    return sorted(PART_PREFIX.parent.glob(PART_PREFIX.name + "[0-9][0-9][0-9]"))


def restore() -> str:
    if DATABASE.exists():
        check_database(DATABASE)
        return "existing database retained"

    parts = archive_parts()
    if not parts and not ARCHIVE.exists():
        raise FileNotFoundError("No health database or compressed archive parts exist")

    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="health-restore-", suffix=".sqlite", dir=DATABASE.parent)
    os.close(fd)
    temporary = Path(name)
    fd, compressed_name = tempfile.mkstemp(prefix="health-restore-", suffix=".gz", dir=DATABASE.parent)
    os.close(fd)
    compressed = Path(compressed_name)
    try:
        with compressed.open("wb") as target:
            if parts:
                expected = [PART_PREFIX.with_name(PART_PREFIX.name + f"{i:03d}") for i in range(len(parts))]
                if parts != expected:
                    raise RuntimeError("Health archive parts are incomplete or out of sequence")
                for part in parts:
                    with part.open("rb") as source:
                        shutil.copyfileobj(source, target)
            else:
                with ARCHIVE.open("rb") as source:
                    shutil.copyfileobj(source, target)
        with gzip.open(compressed, "rb") as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target)
        check_database(temporary)
        os.replace(temporary, DATABASE)
    finally:
        temporary.unlink(missing_ok=True)
        compressed.unlink(missing_ok=True)
    return "health database restored and integrity-checked from archive"


def pack() -> str:
    if not DATABASE.exists():
        raise FileNotFoundError("Live TV health database is missing; refusing to replace its archive")
    with sqlite3.connect(DATABASE) as db:
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("VACUUM")
    check_database(DATABASE)

    fd, name = tempfile.mkstemp(prefix="health-archive-", suffix=".gz", dir=DATABASE.parent)
    os.close(fd)
    compressed = Path(name)
    staged_parts: list[Path] = []
    try:
        with DATABASE.open("rb") as source, compressed.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as target:
                shutil.copyfileobj(source, target)

        with compressed.open("rb") as source:
            index = 0
            while True:
                block = source.read(PART_BYTES)
                if not block:
                    break
                staged = PART_PREFIX.with_name(PART_PREFIX.name + f".tmp{index:03d}")
                staged.write_bytes(block)
                staged_parts.append(staged)
                index += 1

        # Verify the exact concatenated archive before replacing any known-good copy.
        fd, verify_gz_name = tempfile.mkstemp(prefix="health-verify-", suffix=".gz", dir=DATABASE.parent)
        os.close(fd)
        verify_gz = Path(verify_gz_name)
        fd, verify_db_name = tempfile.mkstemp(prefix="health-verify-", suffix=".sqlite", dir=DATABASE.parent)
        os.close(fd)
        verify_db = Path(verify_db_name)
        try:
            with verify_gz.open("wb") as target:
                for staged in staged_parts:
                    with staged.open("rb") as source:
                        shutil.copyfileobj(source, target)
            with gzip.open(verify_gz, "rb") as source, verify_db.open("wb") as target:
                shutil.copyfileobj(source, target)
            check_database(verify_db)
        finally:
            verify_gz.unlink(missing_ok=True)
            verify_db.unlink(missing_ok=True)

        final_parts = []
        for index, staged in enumerate(staged_parts):
            final = PART_PREFIX.with_name(PART_PREFIX.name + f"{index:03d}")
            os.replace(staged, final)
            final_parts.append(final)
        keep = set(final_parts)
        for old in archive_parts():
            if old not in keep:
                old.unlink(missing_ok=True)
        ARCHIVE.unlink(missing_ok=True)  # remove legacy single-file format after verified migration
        DATABASE.unlink()
        for sidecar in (Path(str(DATABASE) + "-wal"), Path(str(DATABASE) + "-shm")):
            sidecar.unlink(missing_ok=True)
    finally:
        compressed.unlink(missing_ok=True)
        for staged in staged_parts:
            staged.unlink(missing_ok=True)

    size = sum(part.stat().st_size for part in final_parts)
    return f"health history archived losslessly in {len(final_parts)} GitHub-safe part(s) ({size} bytes)"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("restore", "pack"))
    command = parser.parse_args().command
    print(restore() if command == "restore" else pack())


if __name__ == "__main__":
    main()
