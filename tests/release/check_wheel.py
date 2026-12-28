"""Verify the built wheel's runnable resources and exclude private artifacts."""
import argparse
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def check(directory: Path) -> None:
    wheels = sorted(directory.glob("trace_clinical-*.whl"))
    if len(wheels) != 1:
        raise ValueError("expected exactly one TRACE wheel")
    with ZipFile(wheels[0]) as archive:
        names = set(archive.namelist())
        required = {
            "trace_clinical/__main__.py",
            "trace_clinical/cli.py",
            "trace_clinical/operator_audit.py",
            "trace_clinical/compose.py",
            "trace_clinical/snapshot_verify.py",
            "trace_clinical/receipt.py",
            "trace_clinical/demo.py",
            "trace_clinical/schema.sql",
            "trace_clinical/medication_vocabulary.json",
            "trace_clinical/static/index.html",
            "trace_clinical/static/trace-mark.svg",
            "trace_clinical/DESIGN-NOTICES.txt",
            "trace_clinical/static/public-sans.ttf",
            "trace_clinical/static/public-sans-OFL.txt",
            "trace_clinical/static/tabler-MIT.txt",
            "trace_clinical/static/app.js",
            "trace_clinical/static/styles.css",
        }
        if not required <= names:
            raise ValueError("missing packaged runtime resources")
        if "trace_clinical/static/credits.html" in names:
            raise ValueError("removed credits page unexpectedly packaged")
        notices = archive.read("trace_clinical/DESIGN-NOTICES.txt").decode("utf-8")
        if (not all(name in notices for name in ("Copyright (c) 2026 Ingot UI (ingotui.com)",
                "Copyright (c) Louis Studios", "Copyright 2015 The Public Sans Project Authors",
                "2020–2026 Paweł Kuna"))
                or notices.count("Permission is hereby granted") != 2
                or notices.count('THE SOFTWARE IS PROVIDED "AS IS"') != 2):
            raise ValueError("incomplete design attribution or license notices")
        entries = [name for name in names if name.endswith(".dist-info/entry_points.txt")]
        if len(entries) != 1 or b"trace = trace_clinical.cli:main" not in archive.read(entries[0]):
            raise ValueError("missing native command")
        if any(
            ".duckdb" in name.lower()
            or PurePosixPath(name).name.lower() in {".env", "state.lock", "linkage.key"}
            or PurePosixPath(name).suffix.lower() in {".csv", ".key", ".zip", ".pem"}
            or name.startswith((".agents/", "data/", "state/"))
            for name in names
        ):
            raise ValueError("unexpected private or non-runtime artifact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    check(parser.parse_args().directory)
    print("TRACE wheel resources and entry point verified.")
