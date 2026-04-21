"""Shared fixtures for the test suite."""

from __future__ import annotations

from datetime import date

import pytest

from src.agent import build_graph
from src.agent.nodes import NodeFactory
from src.compliance import ComplianceValidator
from src.models import (
    ContractRequest,
    ContractType,
    FreelanceTerms,
    LaborContractType,
    LaborTerms,
    NDATerms,
    Party,
)
from src.services import LLMClient, PDFBuilder, TemplateLoader


@pytest.fixture
def freelance_request() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.FREELANCE,
        parties=[
            Party(full_name="Jane Doe", id_number="12345678A", role="Contratista"),
            Party(full_name="Acme S.L.", id_number="B87654321", role="Cliente"),
        ],
        freelance=FreelanceTerms(
            scope="Desarrollo de software a medida",
            start_date=date(2026, 5, 1),
            end_date=date(2026, 6, 30),
            fee_amount=5000,
            fee_currency="EUR",
        ),
    )


@pytest.fixture
def nda_request() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.NDA,
        parties=[
            Party(full_name="Acme S.L.", id_number="B87654321", role="Parte reveladora"),
            Party(full_name="Jane Doe", id_number="12345678A", role="Parte receptora"),
        ],
        nda=NDATerms(
            purpose="Due diligence técnica",
            effective_date=date(2026, 5, 1),
            duration_years=3,
        ),
    )


@pytest.fixture
def labor_request() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.LABOR,
        parties=[
            Party(full_name="Globex SL", id_number="B98765432", role="Empleador"),
            Party(full_name="John Smith", id_number="Z1234567Q", role="Trabajador"),
        ],
        labor=LaborTerms(
            position="Senior Engineer",
            labor_type=LaborContractType.INDEFINITE,
            start_date=date(2026, 6, 1),
            weekly_hours=40,
            salary_amount=5000,
            trial_period_days=90,
        ),
    )


@pytest.fixture
def factory() -> NodeFactory:
    return NodeFactory(
        llm=LLMClient(provider="mock"),
        templates=TemplateLoader(),
        pdf=PDFBuilder(),
        compliance=ComplianceValidator(),
    )


@pytest.fixture
def graph():
    return build_graph()
