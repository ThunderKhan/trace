import csv
import hashlib

import pytest

from trace_clinical.contracts import Audit, HEADERS, SourceRow
from trace_clinical.intake import IntakeError, read_rows, source_fingerprint


def test_logical_rows_reordered_header_and_exact_duplicates(tmp_path):
    source = "conditions"
    header = tuple(reversed(HEADERS[source]))
    row = ("notes, line\nsecond line", "004", "ENC", "P", "", "2020-01-01")
    changed = ("different", *row[1:])
    with (tmp_path / "conditions.csv").open("w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows((header, row, row, ("bad",), ("bad",), (), (), changed))
    rows = list(read_rows(tmp_path, source))
    assert rows == [
        SourceRow(source, 1, dict(zip(header, row))),
        Audit(source, 2, "duplicate", "exact_duplicate"),
        Audit(source, 3, "rejected", "bad_width"),
        Audit(source, 4, "duplicate", "exact_duplicate"),
        Audit(source, 5, "rejected", "blank_row"),
        Audit(source, 6, "duplicate", "exact_duplicate"),
        SourceRow(source, 7, dict(zip(header, changed))),
    ]


@pytest.mark.parametrize("header", [
    "CODE,START,STOP,PATIENT,ENCOUNTER",
    "CODE,START,STOP,PATIENT,ENCOUNTER,CODE",
    "CODE,START,STOP,PATIENT,ENCOUNTER,DESCRIPTION,EXTRA",
    "CODE,START,STOP,PATIENT,ENCOUNTER,",
])
def test_bad_header_aborts_without_exposing_text(tmp_path, header):
    path = tmp_path / "conditions.csv"
    path.write_text(header + "\n", encoding="utf-8")
    with pytest.raises(IntakeError, match="conditions") as error:
        list(read_rows(tmp_path, "conditions"))
    assert header not in str(error.value)


@pytest.mark.parametrize("bad", [b'"PRIVATE_CANARY', b"PRIVATE_CANARY,\xff", b'"closed"unexpected'])
def test_bad_encoding_or_framing_aborts_safely(tmp_path, bad):
    path = tmp_path / "conditions.csv"
    path.write_bytes(",".join(HEADERS["conditions"]).encode() + b"\n" + bad)
    with pytest.raises(IntakeError, match="conditions") as error:
        list(read_rows(tmp_path, "conditions"))
    assert "PRIVATE_CANARY" not in str(error.value)
    assert error.value.__cause__ is None


def test_header_only_and_missing_file(tmp_path):
    with pytest.raises(IntakeError, match="conditions"):
        list(read_rows(tmp_path, "conditions"))
    (tmp_path / "conditions.csv").write_text(",".join(HEADERS["conditions"]) + "\n")
    assert list(read_rows(tmp_path, "conditions")) == []


def test_source_fingerprint_covers_all_raw_file_bytes(tmp_path):
    for s in HEADERS:
        (tmp_path / f"{s}.csv").write_bytes((",".join(HEADERS[s]) + "\n").encode())
    combined = "".join(
        f"{s}:{hashlib.sha256((tmp_path / f'{s}.csv').read_bytes()).hexdigest()}\n"
        for s in sorted(HEADERS)
    )
    expected = hashlib.sha256(combined.encode("ascii")).hexdigest()
    assert source_fingerprint(tmp_path) == expected
    with (tmp_path / "patients.csv").open("ab") as f:
        f.write(b"\r\n")
    assert source_fingerprint(tmp_path) != expected
