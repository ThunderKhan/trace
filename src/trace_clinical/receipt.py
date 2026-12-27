"""Privacy-safe query provenance, not a signature or proof of clinical completeness."""

from collections.abc import Mapping
from typing import Annotated, Literal, Self

from pydantic import Field, ValidationError, field_validator, model_validator

from .contracts import QuerySpec, Released, SCHEMA_VERSION, SCOPE, WireModel
from .validation import exact_decimal

SnapshotRef = Annotated[str, Field(min_length=32, max_length=32, pattern=r"^[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}$")]
RulesVersion = Literal["trace-v1"]
VerificationMethod = Literal["accepted-snapshot-query-equivalence-v1"]


class ReceiptContext(WireModel):
    snapshotRef: SnapshotRef
    rulesVersion: RulesVersion

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, str]) -> Self:
        if metadata.get("approved") != "1" or metadata.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("receipt metadata unavailable")
        try:
            return cls(
                snapshotRef=metadata.get("snapshot_id"),
                rulesVersion=metadata.get("rules_version"),
            )
        except ValidationError:
            raise ValueError("receipt metadata unavailable") from None


class ReceiptVerification(WireModel):
    status: Literal["passed"]
    method: VerificationMethod


class ResearchReceipt(WireModel):
    receiptVersion: Literal["1"]
    snapshotRef: SnapshotRef
    rulesVersion: RulesVersion
    query: QuerySpec
    count: Annotated[int, Field(ge=10)]
    scope: Literal[SCOPE]
    verification: ReceiptVerification

    @field_validator("query")
    @classmethod
    def canonical_query(cls, spec: QuerySpec) -> QuerySpec:
        fields = spec.model_dump(exclude_none=True)
        if spec.lab is not None:
            fields["lab"]["threshold"] = format(exact_decimal(spec.lab.threshold), "f")
        return QuerySpec.model_validate(fields)


class VerifiedReleased(Released):
    receipt: ResearchReceipt

    @model_validator(mode="after")
    def count_agrees(self) -> Self:
        if self.count != self.receipt.count:
            raise ValueError("receipt count does not match released count")
        return self


def build_receipt(spec: QuerySpec, count: int, context: ReceiptContext) -> ResearchReceipt:
    """Caller supplies only a verified, releasable count from the pinned snapshot."""
    return ResearchReceipt(
        receiptVersion="1",
        snapshotRef=context.snapshotRef,
        rulesVersion=context.rulesVersion,
        query=spec,
        count=count,
        scope=SCOPE,
        verification=ReceiptVerification(
            status="passed", method="accepted-snapshot-query-equivalence-v1",
        ),
    )
