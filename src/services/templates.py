"""Template loader and mandatory-clause catalogue."""

from __future__ import annotations

from pathlib import Path

from src.models import ContractType


TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


# Mandatory clauses per contract type. The validator node checks that
# every one of these appears in the drafted output.
MANDATORY_CLAUSES: dict[ContractType, list[str]] = {
    ContractType.FREELANCE: [
        "OBJETO",
        "DURACIÓN",
        "HONORARIOS Y FORMA DE PAGO",
        "CONFIDENCIALIDAD",
        "PROPIEDAD INTELECTUAL",
        "JURISDICCIÓN",
        "FIRMAS",
    ],
    ContractType.NDA: [
        "OBJETO",
        "INFORMACIÓN CONFIDENCIAL",
        "OBLIGACIONES DE LA PARTE RECEPTORA",
        "DURACIÓN",
        "JURISDICCIÓN",
        "FIRMAS",
    ],
    ContractType.LABOR: [
        "OBJETO DEL CONTRATO",
        "DURACIÓN Y PERÍODO DE PRUEBA",
        "JORNADA LABORAL",
        "RETRIBUCIÓN",
        "VACACIONES Y PERMISOS",
        "CONFIDENCIALIDAD",
        "EXTINCIÓN DEL CONTRATO",
        "LEGISLACIÓN APLICABLE",
        "FIRMAS",
    ],
}


TEMPLATE_FILENAMES: dict[ContractType, str] = {
    ContractType.FREELANCE: "freelance_services.md",
    ContractType.NDA: "nda.md",
    ContractType.LABOR: "labor.md",
}


class TemplateLoader:
    """Loads markdown template files and exposes mandatory clauses."""

    def load(self, contract_type: ContractType) -> str:
        path = TEMPLATE_DIR / TEMPLATE_FILENAMES[contract_type]
        return path.read_text(encoding="utf-8")

    def mandatory_clauses(self, contract_type: ContractType) -> list[str]:
        return MANDATORY_CLAUSES[contract_type]
