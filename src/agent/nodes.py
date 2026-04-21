"""Node functions for the contract generation graph."""

from __future__ import annotations

from dataclasses import dataclass

from src.compliance import ComplianceValidator
from src.logging_config import get_logger
from src.models import (
    ContractRequest,
    ContractType,
    DraftedClause,
    FreelanceTerms,
    LaborTerms,
    NDATerms,
)
from src.services import LLMClient, PDFBuilder, TemplateLoader

from .states import ContractState

logger = get_logger("agent.nodes")

SYSTEM_PROMPT = (
    "Eres un asistente legal que redacta cláusulas contractuales en español "
    "claras, correctas y concisas. No inventes datos; usa solo los campos "
    "provistos. El tono es profesional y neutro."
)


@dataclass
class NodeFactory:
    """Builds graph nodes with service clients captured in closure."""

    llm: LLMClient
    templates: TemplateLoader
    pdf: PDFBuilder
    compliance: ComplianceValidator
    max_retries: int = 2

    # -------- 1. Validate --------
    def validate(self, state: ContractState) -> ContractState:
        request = state["request"]
        try:
            ContractRequest.model_validate(request.model_dump())
            logger.info("validate: ok (%s)", request.contract_type.value)
            return {**state, "stage": "compliance", "error": None}
        except Exception as exc:  # noqa: BLE001
            logger.warning("validate: failed with %s", exc)
            return {**state, "stage": "error", "error": str(exc)}

    # -------- 2. Compliance --------
    def check_compliance(self, state: ContractState) -> ContractState:
        request = state["request"]
        report = self.compliance.validate(request)
        logger.info(
            "compliance: %d errors, %d warnings",
            len(report.errors),
            len(report.warnings),
        )
        for issue in report.errors:
            logger.error("compliance ERROR [%s] %s", issue.code, issue.message)
        for issue in report.warnings:
            logger.warning("compliance WARN  [%s] %s", issue.code, issue.message)

        if report.has_errors:
            return {
                **state,
                "compliance_report": report,
                "stage": "error",
                "error": f"Compliance failed: {[e.code for e in report.errors]}",
            }
        return {**state, "compliance_report": report, "stage": "load_template"}

    # -------- 3. Load template --------
    def load_template(self, state: ContractState) -> ContractState:
        request = state["request"]
        template = self.templates.load(request.contract_type)
        mandatory = self.templates.mandatory_clauses(request.contract_type)
        logger.info("load_template: %d mandatory clauses", len(mandatory))
        return {
            **state,
            "template": template,
            "mandatory_clauses": mandatory,
            "stage": "draft",
        }

    # -------- 4. Draft --------
    def draft(self, state: ContractState) -> ContractState:
        request = state["request"]
        mandatory = state["mandatory_clauses"]

        clauses: list[DraftedClause] = []
        for title in mandatory:
            body = self.llm.complete(SYSTEM_PROMPT, self._clause_prompt(request, title))
            clauses.append(DraftedClause(title=title, body=body, mandatory=True))

        logger.info("draft: produced %d clauses", len(clauses))
        return {**state, "clauses": clauses, "stage": "review"}

    # -------- 5. Review --------
    def review(self, state: ContractState) -> ContractState:
        titles = {c.title for c in state["clauses"]}
        missing = [t for t in state["mandatory_clauses"] if t not in titles]
        retries = state.get("retries", 0)

        if missing and retries < self.max_retries:
            logger.warning(
                "review: missing %s, retry %d/%d",
                missing, retries + 1, self.max_retries,
            )
            return {
                **state,
                "missing_clauses": missing,
                "retries": retries + 1,
                "stage": "draft",
            }
        if missing:
            logger.error("review: retries exhausted, still missing %s", missing)
            return {**state, "missing_clauses": missing, "stage": "error",
                    "error": f"Faltan cláusulas obligatorias: {missing}"}
        logger.info("review: all mandatory clauses present")
        return {**state, "missing_clauses": [], "stage": "render"}

    # -------- 6. Render --------
    def render(self, state: ContractState) -> ContractState:
        request = state["request"]
        title = self._contract_title(request.contract_type)
        output_path = f"output/{request.contract_type.value}_contract.pdf"

        path = self.pdf.build(
            output_path=output_path,
            title=title,
            parties=request.parties,
            clauses=state["clauses"],
        )
        logger.info("render: wrote %s", path)
        return {**state, "pdf_path": str(path), "stage": "done"}

    # -------- Helpers --------
    def _contract_title(self, ctype: ContractType) -> str:
        return {
            ContractType.FREELANCE: "CONTRATO DE PRESTACIÓN DE SERVICIOS PROFESIONALES",
            ContractType.NDA: "ACUERDO DE CONFIDENCIALIDAD (NDA)",
            ContractType.LABOR: "CONTRATO DE TRABAJO",
        }[ctype]

    def _clause_prompt(self, request: ContractRequest, clause_title: str) -> str:
        parties_str = "; ".join(
            f"{p.role}: {p.full_name} (ID {p.id_number})" for p in request.parties
        )
        base = f"Partes: {parties_str}. "

        if request.contract_type == ContractType.FREELANCE and request.freelance:
            t: FreelanceTerms = request.freelance
            base += (
                f"Alcance: {t.scope}. Duración: del {t.start_date} al {t.end_date}. "
                f"Honorarios: {t.fee_amount} {t.fee_currency} con pago a "
                f"{t.payment_terms_days} días. Jurisdicción: {t.jurisdiction}. "
            )
        elif request.contract_type == ContractType.NDA and request.nda:
            t_nda: NDATerms = request.nda
            base += (
                f"Finalidad: {t_nda.purpose}. Vigencia desde: {t_nda.effective_date}. "
                f"Duración: {t_nda.duration_years} años. Jurisdicción: {t_nda.jurisdiction}. "
            )
        elif request.contract_type == ContractType.LABOR and request.labor:
            t_lab: LaborTerms = request.labor
            base += (
                f"Puesto: {t_lab.position}. Tipo: {t_lab.labor_type.value}. "
                f"Inicio: {t_lab.start_date}. "
                f"{'Fin: ' + str(t_lab.end_date) + '. ' if t_lab.end_date else ''}"
                f"Jornada: {t_lab.weekly_hours}h/semana. "
                f"Retribución: {t_lab.salary_amount} {t_lab.salary_currency} ({t_lab.salary_period}). "
                f"Período de prueba: {t_lab.trial_period_days} días. "
                f"Jurisdicción: {t_lab.jurisdiction}. "
            )

        return (
            base
            + f"Redacta la cláusula titulada '{clause_title}'. "
              "Devuelve solo el cuerpo de la cláusula, sin el título."
        )
