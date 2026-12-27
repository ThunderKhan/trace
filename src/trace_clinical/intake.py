"""Read exact parsed source rows without recording raw values in diagnostics."""
import csv
import hashlib
from collections.abc import Iterator
from pathlib import Path

from .contracts import HEADERS, Audit, Source, SourceRow


class IntakeError(RuntimeError):
    """Fatal framing, file or header failure; message contains only a source name."""


def _csv_rows(data_dir: Path, source: Source) -> Iterator[list[str]]:
    if source not in HEADERS:
        raise IntakeError("unsupported source")
    try:
        with (data_dir / f"{source}.csv").open(
            "r", newline="", encoding="utf-8-sig"
        ) as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, [])
            expected = HEADERS[source]
            if len(header) != len(expected) or set(header) != set(expected):
                raise IntakeError(f"{source}: invalid header")
            yield header
            yield from reader
    except (OSError, UnicodeError, csv.Error):
        raise IntakeError(f"{source}: unreadable or malformed CSV") from None


def read_rows(data_dir: Path, source: Source) -> Iterator[SourceRow | Audit]:
    rows = _csv_rows(data_dir, source)
    header = next(rows)
    seen: set[tuple[str, ...]] = set()
    for ordinal, row in enumerate(rows, start=1):
        exact = tuple(row)
        if exact in seen:
            yield Audit(source, ordinal, "duplicate", "exact_duplicate")
            continue
        seen.add(exact)
        if not any(value.strip() for value in row):
            yield Audit(source, ordinal, "rejected", "blank_row")
        elif len(row) != len(header):
            yield Audit(source, ordinal, "rejected", "bad_width")
        else:
            yield SourceRow(source, ordinal, dict(zip(header, row, strict=True)))


def count_records(data_dir: Path, source: Source) -> int:
    """Independently count logical data records for publication reconciliation."""
    rows = _csv_rows(data_dir, source)
    next(rows)
    return sum(1 for _ in rows)


def source_fingerprint(data_dir: Path) -> str:
    combined = hashlib.sha256()
    for source in sorted(HEADERS):
        try:
            with (data_dir / f"{source}.csv").open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        except OSError:
            raise IntakeError(f"{source}: unreadable source") from None
        combined.update(f"{source}:{digest}\n".encode("ascii"))
    return combined.hexdigest()
