"""Focused composition contract; raw and SQL evaluation remain separately owned."""
from copy import deepcopy

import duckdb
import pytest

from trace_clinical import compose
from trace_clinical.verify import ReferenceError


EXPECTED = {
    "official": {"diagnosisCode": "44054006", "ingredient": "metformin", "minAgeAtFirstUse": 18,
                 "lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "after"}},
    "diagnosis": {"diagnosisCode": "44054006"},
    "medication": {"ingredient": "metformin"},
    "lab": {"lab": {"code": "4548-4", "unit": "%", "operator": ">", "threshold": "5.7", "timing": "any"}},
}


def _members(n):
    return frozenset(f"generated-private-member-{index}" for index in range(n))


def _exercise(tmp_path, monkeypatch, sql, raw):
    candidate = tmp_path / "candidate.duckdb"
    with duckdb.connect(str(candidate)):
        pass
    support_calls, member_calls, raw_calls = [], [], []

    def identify(spec):
        return next(name for name, expected in EXPECTED.items()
                    if spec.model_dump(exclude_none=True) == expected)

    def supports(db, spec):
        name = identify(spec)
        support_calls.append(name)
        return sql[name] is not None

    def membership(db, spec):
        name = identify(spec)
        member_calls.append(name)
        return sql[name]

    def reference(directory, key):
        raw_calls.append((directory, key))
        if isinstance(raw, Exception):
            raise raw
        return raw

    monkeypatch.setattr(compose, "supports_query", supports)
    monkeypatch.setattr(compose, "qualifying_membership", membership)
    monkeypatch.setattr(compose, "reference_protocol_memberships", reference, raising=False)
    status = compose._verify(candidate, tmp_path, bytes(32))
    return status, support_calls, member_calls, raw_calls


@pytest.mark.parametrize("official,expected", [(_members(10), "passed"), (_members(9), "withheld"),
                                                (frozenset(), "withheld"), (None, "withheld")])
def test_four_canonical_specs_and_official_release_status(tmp_path, monkeypatch, official, expected):
    sql = {"official": official, "diagnosis": _members(12),
           "medication": None if official is None else _members(14), "lab": _members(13)}
    status, supports, membership, raw = _exercise(tmp_path, monkeypatch, sql, deepcopy(sql))
    assert status == expected
    assert supports == list(EXPECTED)
    assert membership == [name for name in EXPECTED if sql[name] is not None]
    assert raw == [(tmp_path, bytes(32))]


@pytest.mark.parametrize("mutation", ["same_count_swap", "unsupported_vs_empty", "missing", "extra", "source_error"])
def test_any_protocol_disagreement_fails_closed(tmp_path, monkeypatch, mutation):
    sql = {"official": _members(10), "diagnosis": _members(12),
           "medication": None, "lab": frozenset()}
    raw = deepcopy(sql)
    if mutation == "same_count_swap":
        raw["diagnosis"] = (raw["diagnosis"] - {"generated-private-member-0"}) | {"different-generated-member"}
        assert len(raw["diagnosis"]) == len(sql["diagnosis"])
    elif mutation == "unsupported_vs_empty":
        raw["medication"] = frozenset()
    elif mutation == "missing":
        del raw["lab"]
    elif mutation == "extra":
        raw["unknown"] = _members(1)
    else:
        raw = ReferenceError("source reference unavailable")
    status, _, _, calls = _exercise(tmp_path, monkeypatch, sql, raw)
    assert status == "failed"
    assert calls == [(tmp_path, bytes(32))]
