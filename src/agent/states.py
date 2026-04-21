"""Typed state for the contract generation graph."""

from __future__ import annotations

from typing import Literal, TypedDict

from src.compliance import ComplianceReport
from src.models import ContractRequest, DraftedClause


Stage = Literal[
    "validate",
    "compliance",
    "load_template",
    "draft",
    "review",
    "render",
    "done",
    "error",
]


class ContractState(TypedDict, total=False):
    # Input
    request: ContractRequest

    # Compliance
    compliance_report: ComplianceReport | None

    # Intermediate outputs
    template: str
    mandatory_clauses: list[str]
    clauses: list[DraftedClause]
    missing_clauses: list[str]

    # Final output
    pdf_path: str

    # Flow control
    stage: Stage
    retries: int
    error: str | None
