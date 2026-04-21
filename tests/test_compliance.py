"""Unit tests for the declarative compliance rules."""

from __future__ import annotations

from datetime import date

from src.compliance import ComplianceSeverity, ComplianceValidator
from src.models import (
    ContractRequest,
    ContractType,
    FreelanceTerms,
    LaborContractType,
    LaborTerms,
    NDATerms,
    Party,
)


def _parties():
    return [
        Party(full_name="A SA", id_number="111", role="Cliente"),
        Party(full_name="B SL", id_number="222", role="Contratista"),
    ]


def test_nda_over_5_years_is_error():
    request = ContractRequest(
        contract_type=ContractType.NDA,
        parties=_parties(),
        nda=NDATerms(
            purpose="test",
            effective_date=date(2026, 1, 1),
            duration_years=10,
        ),
    )
    report = ComplianceValidator().validate(request)
    assert report.has_errors
    assert any(i.code == "NDA_DURATION_TOO_LONG" for i in report.errors)


def test_freelance_payment_terms_over_60_days_is_warning():
    request = ContractRequest(
        contract_type=ContractType.FREELANCE,
        parties=_parties(),
        freelance=FreelanceTerms(
            scope="test",
            start_date=date(2026, 5, 1),
            end_date=date(2026, 6, 30),
            fee_amount=1000,
            payment_terms_days=90,
        ),
    )
    report = ComplianceValidator().validate(request)
    assert not report.has_errors
    assert any(i.code == "FREELANCE_PAYMENT_TOO_LONG" for i in report.warnings)


def test_labor_over_40_hours_is_error():
    request = ContractRequest(
        contract_type=ContractType.LABOR,
        parties=_parties(),
        labor=LaborTerms(
            position="Dev",
            labor_type=LaborContractType.INDEFINITE,
            start_date=date(2026, 5, 1),
            weekly_hours=50,
            salary_amount=4000,
        ),
    )
    report = ComplianceValidator().validate(request)
    assert report.has_errors
    assert any(i.code == "LABOR_HOURS_EXCEED_LEGAL_MAX" for i in report.errors)


def test_duplicate_parties_detected():
    request = ContractRequest(
        contract_type=ContractType.NDA,
        parties=[
            Party(full_name="Same Corp", id_number="111", role="Parte reveladora"),
            Party(full_name="Same Corp", id_number="222", role="Parte receptora"),
        ],
        nda=NDATerms(
            purpose="test",
            effective_date=date(2026, 5, 1),
            duration_years=2,
        ),
    )
    report = ComplianceValidator().validate(request)
    assert any(i.code == "DUPLICATE_PARTIES" for i in report.errors)


def test_clean_request_has_no_errors(freelance_request):
    report = ComplianceValidator().validate(freelance_request)
    assert not report.has_errors
