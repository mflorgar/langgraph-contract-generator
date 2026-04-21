"""Typed data models for contract inputs and outputs."""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class ContractType(str, Enum):
    FREELANCE = "freelance"
    NDA = "nda"
    LABOR = "labor"


class Party(BaseModel):
    """One of the parties in the contract."""

    full_name: str = Field(..., min_length=2)
    id_number: str = Field(..., min_length=3, description="DNI, CUIT, RFC, etc.")
    role: str = Field(..., description='e.g. "Contratista", "Empleador"')
    address: str = ""
    email: str = ""


class FreelanceTerms(BaseModel):
    scope: str = Field(..., description="Alcance del servicio a prestar.")
    start_date: date
    end_date: date
    fee_amount: float = Field(..., gt=0)
    fee_currency: str = Field(default="EUR", min_length=3, max_length=3)
    payment_terms_days: int = Field(default=30, ge=0, le=180)
    jurisdiction: str = "España"

    @field_validator("end_date")
    @classmethod
    def _end_after_start(cls, v: date, info):
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("end_date must be >= start_date")
        return v


class NDATerms(BaseModel):
    purpose: str
    effective_date: date
    duration_years: int = Field(default=2, ge=1, le=20)
    jurisdiction: str = "España"


class LaborContractType(str, Enum):
    INDEFINITE = "indefinite"
    FIXED_TERM = "fixed_term"
    PART_TIME = "part_time"


class LaborTerms(BaseModel):
    position: str = Field(..., description="Puesto de trabajo")
    labor_type: LaborContractType = LaborContractType.INDEFINITE
    start_date: date
    end_date: date | None = None  # None for indefinite
    weekly_hours: int = Field(default=40, ge=1, le=60)
    salary_amount: float = Field(..., gt=0)
    salary_currency: str = Field(default="EUR", min_length=3, max_length=3)
    salary_period: str = Field(default="mensual", description="mensual, anual, semanal")
    trial_period_days: int = Field(default=30, ge=0, le=180)
    jurisdiction: str = "España"

    @field_validator("end_date")
    @classmethod
    def _end_required_for_fixed_term(cls, v, info):
        if info.data.get("labor_type") == LaborContractType.FIXED_TERM and v is None:
            raise ValueError("end_date required when labor_type is fixed_term")
        if v is not None:
            start = info.data.get("start_date")
            if start and v < start:
                raise ValueError("end_date must be >= start_date")
        return v


class ContractRequest(BaseModel):
    """Entry point: user describes which contract they need."""

    contract_type: ContractType
    parties: list[Party] = Field(..., min_length=2, max_length=4)
    freelance: FreelanceTerms | None = None
    nda: NDATerms | None = None
    labor: LaborTerms | None = None

    @field_validator("freelance")
    @classmethod
    def _check_freelance(cls, v, info):
        if info.data.get("contract_type") == ContractType.FREELANCE and v is None:
            raise ValueError("freelance terms required when contract_type is freelance")
        return v

    @field_validator("nda")
    @classmethod
    def _check_nda(cls, v, info):
        if info.data.get("contract_type") == ContractType.NDA and v is None:
            raise ValueError("nda terms required when contract_type is nda")
        return v

    @field_validator("labor")
    @classmethod
    def _check_labor(cls, v, info):
        if info.data.get("contract_type") == ContractType.LABOR and v is None:
            raise ValueError("labor terms required when contract_type is labor")
        return v


class DraftedClause(BaseModel):
    """A single clause produced by the drafting step."""

    title: str
    body: str
    mandatory: bool = False
