from decimal import localcontext

import pytest
from pydantic import ValidationError

from trace_clinical.compose import RULES_VERSION
from trace_clinical.contracts import QuerySpec, SCOPE
from trace_clinical.receipt import (
    ReceiptContext, ResearchReceipt, VerifiedReleased, build_receipt,
)


SNAPSHOT = "1234567890ab4def8abc0123456789ab"
OTHER_SNAPSHOT = "1234567890ab4def9abc0123456789ab"


def metadata(**changes):
    return {
        "approved": "1",
        "schema_version": "1",
        "rules_version": RULES_VERSION,
        "snapshot_id": SNAPSHOT,
        "key_fingerprint": "TEST_ONLY_SECRET_CANARY",
        "source_fingerprint": "TEST_ONLY_SOURCE_CANARY",
        "verification_snapshot": "TEST_ONLY_PRIVATE_BINDING_CANARY",
        **changes,
    }


def spec(threshold="5.7000", timing=None):
    lab = {"code": "4548-4", "unit": "%", "operator": ">", "threshold": threshold}
    if timing is not None:
        lab["timing"] = timing
    return QuerySpec.model_validate({"diagnosisCode": "44054006", "lab": lab})


def payload(receipt):
    return receipt.model_dump(mode="json", exclude_none=True)


def test_closed_reproducible_receipt_and_canonical_spec():
    context = ReceiptContext.from_metadata(metadata())
    first = build_receipt(spec(), 10, context)
    second = build_receipt(spec("57e-1", "any"), 10, context)
    expected = {
        "receiptVersion": "1",
        "snapshotRef": SNAPSHOT,
        "rulesVersion": RULES_VERSION,
        "query": {
            "diagnosisCode": "44054006",
            "lab": {"code": "4548-4", "unit": "%", "operator": ">",
                    "threshold": "5.7", "timing": "any"},
        },
        "count": 10,
        "scope": SCOPE,
        "verification": {"status": "passed", "method": "accepted-snapshot-query-equivalence-v1"},
    }
    assert payload(first) == payload(second) == expected
    assert first.model_dump_json(exclude_none=True) == second.model_dump_json(exclude_none=True)
    assert spec().lab.threshold == "5.7000"


def test_receipt_decimal_roundtrip_independent_of_decimal_context():
    context = ReceiptContext.from_metadata(metadata())
    with localcontext() as decimal_context:
        decimal_context.prec = 2
        extreme = build_receipt(spec("12345678901234567890.1234567890123456780000"), 10, context)
        small = build_receipt(spec("1e-18"), 10, context)
        zero = build_receipt(spec("-0E-100"), 10, context)
    assert extreme.query.lab.threshold == "12345678901234567890.123456789012345678"
    assert small.query.lab.threshold == "0.000000000000000001"
    assert zero.query.lab.threshold == "0"


def test_snapshot_reference_changes_without_other_metadata():
    a = build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata()))
    b = build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata(snapshot_id=OTHER_SNAPSHOT)))
    assert a.snapshotRef != b.snapshotRef
    other = payload(b)
    other["snapshotRef"] = SNAPSHOT
    assert other == payload(a)
    wire = a.model_dump_json(exclude_none=True)
    assert "CANARY" not in wire
    assert "fingerprint" not in wire


@pytest.mark.parametrize("changes", [
    {"approved": "0"}, {"schema_version": "999"}, {"rules_version": "TEST_ONLY_CANARY"},
    {"snapshot_id": "TEST_ONLY_CANARY"}, {"snapshot_id": "f" * 64},
    {"snapshot_id": "a" * 32}, {"snapshot_id": SNAPSHOT.upper()},
    {"snapshot_id": None}, {"snapshot_id": ""}, {"rules_version": None},
])
def test_metadata_fails_closed_without_echo(changes):
    with pytest.raises(ValueError, match="receipt metadata unavailable") as err:
        ReceiptContext.from_metadata(metadata(**changes))
    assert "CANARY" not in str(err.value)


@pytest.mark.parametrize("count", [0, 1, 9, "10", True, 10.0])
def test_small_or_noninteger_counts_never_form_receipt(count):
    with pytest.raises(ValidationError):
        build_receipt(spec(), count, ReceiptContext.from_metadata(metadata()))


def test_envelope_count_must_agree_with_receipt():
    receipt = build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata()))
    release = VerifiedReleased(count=10, receipt=receipt)
    assert release.model_dump(mode="json", exclude_none=True) == {
        "status": "released", "count": 10, "receipt": payload(receipt),
    }
    with pytest.raises(ValidationError, match="count"):
        VerifiedReleased(count=11, receipt=receipt)
    with pytest.raises(ValidationError):
        VerifiedReleased(count=9, receipt=receipt)


@pytest.mark.parametrize("extra", ["patient_key", "members", "source_fingerprint", "audit", "raw_rows"])
def test_closed_receipt_and_verification_nested_schema(extra):
    receipt = build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata()))
    data = payload(receipt)
    data[extra] = "TEST_ONLY_PRIVATE_CANARY"
    with pytest.raises(ValidationError):
        ResearchReceipt.model_validate(data)
    data = payload(receipt)
    data["verification"][extra] = "TEST_ONLY_PRIVATE_CANARY"
    with pytest.raises(ValidationError):
        ResearchReceipt.model_validate(data)
    data = payload(receipt)
    data["query"][extra] = "TEST_ONLY_PRIVATE_CANARY"
    with pytest.raises(ValidationError):
        ResearchReceipt.model_validate(data)


def test_only_passed_and_known_method_allowed():
    base = payload(build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata())))
    for verification in [
        {"status": "withheld", "method": "accepted-snapshot-query-equivalence-v1"},
        {"status": "passed", "method": "raw-source-clinical-completeness"},
    ]:
        with pytest.raises(ValidationError):
            ResearchReceipt.model_validate({**base, "verification": verification})


@pytest.mark.parametrize("missing", ["receiptVersion", "snapshotRef", "rulesVersion", "query",
                                     "count", "scope", "verification"])
def test_incomplete_receipt_cannot_acquire_default_verification_claim(missing):
    data = payload(build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata())))
    del data[missing]
    with pytest.raises(ValidationError):
        ResearchReceipt.model_validate(data)


@pytest.mark.parametrize("missing", ["status", "method"])
def test_incomplete_verification_is_not_assumed_passed(missing):
    data = payload(build_receipt(spec(), 10, ReceiptContext.from_metadata(metadata())))
    del data["verification"][missing]
    with pytest.raises(ValidationError):
        ResearchReceipt.model_validate(data)
