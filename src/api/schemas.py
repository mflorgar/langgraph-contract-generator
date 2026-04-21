"""Response schemas for the FastAPI server."""

from __future__ import annotations

from pydantic import BaseModel

from src.models import ContractType


class HealthResponse(BaseModel):
    status: str


class ContractResponse(BaseModel):
    contract_type: ContractType
    pdf_path: str
    download_url: str
    clauses_count: int
    compliance_warnings: list[str] = []


class ErrorResponse(BaseModel):
    detail: str | dict
