"""Declarative compliance rules over ContractRequest.

The validator returns a ComplianceReport with two buckets:
- errors: stop the pipeline (they would make the contract invalid)
- warnings: surface to the operator but do not block

New rules are added by appending to the `_rules_*` functions and
always returning `ComplianceIssue` objects. No graph changes needed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Callable

from src.models import (
    ContractRequest,
    ContractType,
    FreelanceTerms,
    LaborContractType,
    LaborTerms,
    NDATerms,
)


class ComplianceSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass
class ComplianceIssue:
    code: str
    message: str
    severity: ComplianceSeverity


@dataclass
class ComplianceReport:
    issues: list[ComplianceIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ComplianceIssue]:
        return [i for i in self.issues if i.severity == ComplianceSeverity.ERROR]

    @property
    def warnings(self) -> list[ComplianceIssue]:
        return [i for i in self.issues if i.severity == ComplianceSeverity.WARNING]

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)


# ---- Rule catalog ---------------------------------------------------

def _rules_freelance(terms: FreelanceTerms) -> list[ComplianceIssue]:
    issues: list[ComplianceIssue] = []
    if terms.payment_terms_days > 60:
        issues.append(ComplianceIssue(
            code="FREELANCE_PAYMENT_TOO_LONG",
            message=(
                f"Plazo de pago de {terms.payment_terms_days} días supera "
                "el máximo recomendado de 60."
            ),
            severity=ComplianceSeverity.WARNING,
        ))
    duration = (terms.end_date - terms.start_date).days
    if duration > 365 * 2:
        issues.append(ComplianceIssue(
            code="FREELANCE_TOO_LONG",
            message="Duración del contrato supera los 2 años; revisar si no debería ser laboral.",
            severity=ComplianceSeverity.WARNING,
        ))
    return issues


def _rules_nda(terms: NDATerms) -> list[ComplianceIssue]:
    issues: list[ComplianceIssue] = []
    if terms.duration_years > 5:
        issues.append(ComplianceIssue(
            code="NDA_DURATION_TOO_LONG",
            message=(
                f"Duración del NDA ({terms.duration_years} años) supera "
                "los 5 años usualmente exigibles."
            ),
            severity=ComplianceSeverity.ERROR,
        ))
    if terms.effective_date < date.today():
        issues.append(ComplianceIssue(
            code="NDA_EFFECTIVE_DATE_IN_PAST",
            message="La fecha de entrada en vigor está en el pasado.",
            severity=ComplianceSeverity.WARNING,
        ))
    return issues


def _rules_labor(terms: LaborTerms) -> list[ComplianceIssue]:
    issues: list[ComplianceIssue] = []
    if terms.weekly_hours > 40:
        issues.append(ComplianceIssue(
            code="LABOR_HOURS_EXCEED_LEGAL_MAX",
            message=(
                f"Jornada de {terms.weekly_hours}h/semana supera el máximo "
                "legal estándar de 40h."
            ),
            severity=ComplianceSeverity.ERROR,
        ))
    if terms.trial_period_days > 180:
        issues.append(ComplianceIssue(
            code="LABOR_TRIAL_PERIOD_TOO_LONG",
            message=f"Período de prueba de {terms.trial_period_days} días supera el máximo permitido.",
            severity=ComplianceSeverity.ERROR,
        ))
    if terms.labor_type == LaborContractType.FIXED_TERM and terms.end_date is None:
        issues.append(ComplianceIssue(
            code="LABOR_FIXED_TERM_NEEDS_END_DATE",
            message="Los contratos de duración determinada requieren fecha de fin.",
            severity=ComplianceSeverity.ERROR,
        ))
    return issues


_DISPATCH: dict[ContractType, Callable[[object], list[ComplianceIssue]]] = {
    ContractType.FREELANCE: lambda r: _rules_freelance(r.freelance),  # type: ignore[arg-type]
    ContractType.NDA: lambda r: _rules_nda(r.nda),                    # type: ignore[arg-type]
    ContractType.LABOR: lambda r: _rules_labor(r.labor),              # type: ignore[arg-type]
}


class ComplianceValidator:
    """Runs the applicable rules for a given ContractRequest."""

    def validate(self, request: ContractRequest) -> ComplianceReport:
        issues = _DISPATCH[request.contract_type](request)
        # Global rules shared across contract types
        if len({p.full_name for p in request.parties}) != len(request.parties):
            issues.append(ComplianceIssue(
                code="DUPLICATE_PARTIES",
                message="Hay partes duplicadas por nombre.",
                severity=ComplianceSeverity.ERROR,
            ))
        return ComplianceReport(issues=issues)
