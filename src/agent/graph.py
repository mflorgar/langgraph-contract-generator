"""LangGraph wiring for the contract generator."""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from src.compliance import ComplianceValidator
from src.services import LLMClient, PDFBuilder, TemplateLoader

from .nodes import NodeFactory
from .states import ContractState


def build_graph(
    llm: LLMClient | None = None,
    templates: TemplateLoader | None = None,
    pdf: PDFBuilder | None = None,
    compliance: ComplianceValidator | None = None,
):
    """Compile the contract-generation state machine.

    Flow:
        validate → compliance → load_template → draft → review
                                                          │
                                           ┌──────────────┼─────────────┐
                                           ▼ ok           ▼ missing     ▼ exhausted
                                         render        back to draft    error → END
                                           │
                                           ▼
                                          END
    """
    nodes = NodeFactory(
        llm=llm or LLMClient(),
        templates=templates or TemplateLoader(),
        pdf=pdf or PDFBuilder(),
        compliance=compliance or ComplianceValidator(),
    )

    graph = StateGraph(ContractState)
    graph.add_node("validate", nodes.validate)
    graph.add_node("compliance", nodes.check_compliance)
    graph.add_node("load_template", nodes.load_template)
    graph.add_node("draft", nodes.draft)
    graph.add_node("review", nodes.review)
    graph.add_node("render", nodes.render)

    graph.set_entry_point("validate")

    def _after_validate(state: ContractState) -> str:
        return "compliance" if state.get("stage") == "compliance" else END

    graph.add_conditional_edges("validate", _after_validate, {
        "compliance": "compliance",
        END: END,
    })

    def _after_compliance(state: ContractState) -> str:
        return "load_template" if state.get("stage") == "load_template" else END

    graph.add_conditional_edges("compliance", _after_compliance, {
        "load_template": "load_template",
        END: END,
    })

    graph.add_edge("load_template", "draft")
    graph.add_edge("draft", "review")

    def _after_review(state: ContractState) -> str:
        stage = state.get("stage")
        if stage == "render":
            return "render"
        if stage == "draft":
            return "draft"
        return END

    graph.add_conditional_edges("review", _after_review, {
        "render": "render",
        "draft": "draft",
        END: END,
    })

    graph.add_edge("render", END)

    return graph.compile()
