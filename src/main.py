"""CLI demo: generates three example contracts (freelance + NDA + labor)."""

from __future__ import annotations

from datetime import date

from dotenv import load_dotenv

from src.agent import build_graph
from src.logging_config import configure_logging, get_logger
from src.models import (
    ContractRequest,
    ContractType,
    FreelanceTerms,
    LaborContractType,
    LaborTerms,
    NDATerms,
    Party,
)


logger = get_logger("main")


def _freelance_example() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.FREELANCE,
        parties=[
            Party(
                full_name="Maria Flores",
                id_number="X1234567Y",
                role="Contratista",
                address="Paris, Francia",
                email="maria@example.com",
            ),
            Party(
                full_name="Acme Corp",
                id_number="B12345678",
                role="Cliente",
                address="Madrid, España",
                email="legal@acme.example",
            ),
        ],
        freelance=FreelanceTerms(
            scope="Diseño e implementación de un agente conversacional para agendar citas",
            start_date=date(2026, 5, 1),
            end_date=date(2026, 8, 31),
            fee_amount=12000,
            fee_currency="EUR",
            payment_terms_days=30,
            jurisdiction="España",
        ),
    )


def _nda_example() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.NDA,
        parties=[
            Party(full_name="Acme Corp", id_number="B12345678", role="Parte reveladora"),
            Party(full_name="Maria Flores", id_number="X1234567Y", role="Parte receptora"),
        ],
        nda=NDATerms(
            purpose="Evaluación de una posible colaboración en proyectos de IA",
            effective_date=date(2026, 5, 1),
            duration_years=2,
            jurisdiction="España",
        ),
    )


def _labor_example() -> ContractRequest:
    return ContractRequest(
        contract_type=ContractType.LABOR,
        parties=[
            Party(
                full_name="Globex SL",
                id_number="B98765432",
                role="Empleador",
                address="Barcelona, España",
            ),
            Party(
                full_name="Juan Pérez",
                id_number="12345678Z",
                role="Trabajador",
                address="Barcelona, España",
            ),
        ],
        labor=LaborTerms(
            position="AI Engineer",
            labor_type=LaborContractType.INDEFINITE,
            start_date=date(2026, 6, 1),
            weekly_hours=40,
            salary_amount=4500,
            salary_currency="EUR",
            salary_period="mensual",
            trial_period_days=90,
            jurisdiction="España",
        ),
    )


def _run(request: ContractRequest) -> None:
    graph = build_graph()
    result = graph.invoke({"request": request, "stage": "validate", "retries": 0})
    compliance = result.get("compliance_report")
    warnings = [i.code for i in getattr(compliance, "warnings", [])] if compliance else []

    logger.info(
        "%s: stage=%s clauses=%d missing=%s warnings=%s pdf=%s",
        request.contract_type.value.upper(),
        result.get("stage"),
        len(result.get("clauses", [])),
        result.get("missing_clauses", []),
        warnings,
        result.get("pdf_path"),
    )


def main() -> None:
    load_dotenv()
    configure_logging()
    _run(_freelance_example())
    _run(_nda_example())
    _run(_labor_example())


if __name__ == "__main__":
    main()
