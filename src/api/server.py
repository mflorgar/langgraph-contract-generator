"""FastAPI HTTP server for the contract generator."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse

from src.agent import build_graph
from src.logging_config import configure_logging, get_logger
from src.models import ContractRequest

from .schemas import ContractResponse, ErrorResponse, HealthResponse

configure_logging()
logger = get_logger("api.server")


def create_app() -> FastAPI:
    app = FastAPI(
        title="LangGraph Contract Generator",
        description=(
            "Multi-step contract generation pipeline built with LangGraph, "
            "pydantic validation and PDF rendering. Supports freelance, NDA "
            "and labor contracts."
        ),
        version="0.2.0",
    )

    graph = build_graph()

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    @app.post(
        "/contracts",
        response_model=ContractResponse,
        responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
        tags=["contracts"],
    )
    def create_contract(request: ContractRequest) -> ContractResponse:
        logger.info("POST /contracts type=%s", request.contract_type.value)
        result = graph.invoke(
            {"request": request, "stage": "validate", "retries": 0}
        )

        stage = result.get("stage")
        if stage != "done":
            logger.warning("contract generation ended with stage=%s", stage)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "stage": stage,
                    "error": result.get("error"),
                    "missing_clauses": result.get("missing_clauses", []),
                    "compliance_errors": [
                        i.code for i in getattr(result.get("compliance_report"), "errors", [])
                    ],
                },
            )

        compliance = result.get("compliance_report")
        return ContractResponse(
            contract_type=request.contract_type,
            pdf_path=result["pdf_path"],
            clauses_count=len(result.get("clauses", [])),
            download_url=f"/contracts/{Path(result['pdf_path']).name}",
            compliance_warnings=[i.code for i in getattr(compliance, "warnings", [])] if compliance else [],
        )

    @app.get("/contracts/{filename}", tags=["contracts"])
    def download_contract(filename: str):
        path = Path("output") / filename
        if not path.exists() or not path.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contract PDF not found",
            )
        return FileResponse(path, media_type="application/pdf", filename=filename)

    return app


app = create_app()
