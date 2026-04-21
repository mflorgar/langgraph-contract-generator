"""End-to-end tests for the contract generation graph."""

from datetime import date
from pathlib import Path

import pytest

from src.models import FreelanceTerms


def test_freelance_contract_full_flow(tmp_path, monkeypatch, graph, freelance_request):
    monkeypatch.chdir(tmp_path)
    result = graph.invoke({"request": freelance_request, "stage": "validate", "retries": 0})

    assert result["stage"] == "done"
    assert result["missing_clauses"] == []
    titles = {c.title for c in result["clauses"]}
    assert {"OBJETO", "HONORARIOS Y FORMA DE PAGO", "FIRMAS"}.issubset(titles)
    assert Path(result["pdf_path"]).exists()


def test_nda_contract_full_flow(tmp_path, monkeypatch, graph, nda_request):
    monkeypatch.chdir(tmp_path)
    result = graph.invoke({"request": nda_request, "stage": "validate", "retries": 0})

    assert result["stage"] == "done"
    titles = {c.title for c in result["clauses"]}
    assert {"INFORMACIÓN CONFIDENCIAL", "OBLIGACIONES DE LA PARTE RECEPTORA"}.issubset(titles)
    assert Path(result["pdf_path"]).exists()


def test_labor_contract_full_flow(tmp_path, monkeypatch, graph, labor_request):
    monkeypatch.chdir(tmp_path)
    result = graph.invoke({"request": labor_request, "stage": "validate", "retries": 0})

    assert result["stage"] == "done"
    titles = {c.title for c in result["clauses"]}
    assert {"JORNADA LABORAL", "RETRIBUCIÓN", "EXTINCIÓN DEL CONTRATO"}.issubset(titles)
    assert Path(result["pdf_path"]).exists()


def test_invalid_dates_raise_validation_error():
    with pytest.raises(Exception):
        FreelanceTerms(
            scope="test",
            start_date=date(2026, 6, 30),
            end_date=date(2026, 5, 1),  # before start
            fee_amount=100,
        )
