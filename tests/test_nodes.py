"""Unit tests for individual node functions."""

from __future__ import annotations

from datetime import date

from src.models import DraftedClause


def test_validate_ok(factory, freelance_request):
    state = factory.validate({"request": freelance_request, "retries": 0})
    assert state["stage"] == "compliance"
    assert state["error"] is None


def test_compliance_flags_long_freelance_payment_terms(factory, freelance_request):
    # Tweak the request to trigger a warning
    freelance_request.freelance.payment_terms_days = 120
    state = factory.check_compliance({"request": freelance_request, "retries": 0})
    assert state["stage"] == "load_template"
    assert len(state["compliance_report"].warnings) >= 1


def test_compliance_blocks_labor_over_40h(factory, labor_request):
    # Use model_copy to bypass model-level validator since weekly_hours <= 60
    labor_request.labor.weekly_hours = 50
    state = factory.check_compliance({"request": labor_request, "retries": 0})
    assert state["stage"] == "error"
    assert "LABOR_HOURS_EXCEED_LEGAL_MAX" in state["error"]


def test_load_template_returns_mandatory(factory, freelance_request):
    state = factory.load_template({"request": freelance_request, "retries": 0})
    assert state["stage"] == "draft"
    assert "OBJETO" in state["mandatory_clauses"]
    assert "FIRMAS" in state["mandatory_clauses"]


def test_draft_produces_one_clause_per_mandatory(factory, freelance_request):
    templates = factory.templates
    mandatory = templates.mandatory_clauses(freelance_request.contract_type)
    state = factory.draft({
        "request": freelance_request,
        "mandatory_clauses": mandatory,
        "retries": 0,
    })
    assert state["stage"] == "review"
    assert len(state["clauses"]) == len(mandatory)


def test_review_goes_to_render_when_all_present(factory, freelance_request):
    mandatory = factory.templates.mandatory_clauses(freelance_request.contract_type)
    clauses = [DraftedClause(title=t, body="x", mandatory=True) for t in mandatory]
    state = factory.review({
        "request": freelance_request,
        "mandatory_clauses": mandatory,
        "clauses": clauses,
        "retries": 0,
    })
    assert state["stage"] == "render"
    assert state["missing_clauses"] == []


def test_review_loops_back_when_missing(factory, freelance_request):
    mandatory = factory.templates.mandatory_clauses(freelance_request.contract_type)
    incomplete = [DraftedClause(title=mandatory[0], body="x", mandatory=True)]
    state = factory.review({
        "request": freelance_request,
        "mandatory_clauses": mandatory,
        "clauses": incomplete,
        "retries": 0,
    })
    assert state["stage"] == "draft"
    assert state["retries"] == 1
    assert len(state["missing_clauses"]) == len(mandatory) - 1


def test_review_errors_when_retries_exhausted(factory, freelance_request):
    mandatory = factory.templates.mandatory_clauses(freelance_request.contract_type)
    incomplete = [DraftedClause(title=mandatory[0], body="x", mandatory=True)]
    state = factory.review({
        "request": freelance_request,
        "mandatory_clauses": mandatory,
        "clauses": incomplete,
        "retries": factory.max_retries,
    })
    assert state["stage"] == "error"
    assert state["missing_clauses"]


def test_render_writes_pdf(factory, freelance_request, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    mandatory = factory.templates.mandatory_clauses(freelance_request.contract_type)
    clauses = [DraftedClause(title=t, body="x", mandatory=True) for t in mandatory]
    state = factory.render({
        "request": freelance_request,
        "mandatory_clauses": mandatory,
        "clauses": clauses,
        "retries": 0,
    })
    assert state["stage"] == "done"
    from pathlib import Path
    assert Path(state["pdf_path"]).exists()
