# Architecture

## Overview

A multi-step contract generation pipeline built with **LangGraph**. The
graph takes a strongly-typed `ContractRequest` (validated by pydantic),
runs it through a compliance catalogue with declarative rules, picks
the right template, drafts every clause with an LLM, verifies the
mandatory set, and renders a clean PDF. The whole pipeline is exposed
as a REST API.

If a clause is missing after drafting, the graph loops back and
re-drafts up to `max_retries` times. If compliance surfaces errors,
the pipeline stops before touching the LLM. This is the kind of
safety net that distinguishes a demo from a production workflow.

## State machine

```
┌──────────┐    ┌────────────┐    ┌──────────────┐    ┌────────┐    ┌────────┐
│ validate │──▶│ compliance │──▶│ load_template│──▶│ draft  │──▶│ review │
└────┬─────┘    └─────┬──────┘    └──────────────┘    └────────┘    └───┬────┘
     │ invalid        │ errors                                         │
     ▼                ▼                                         ┌──────┼──────────┐
    END              END                               all ok  ▼      ▼ missing  ▼ exhausted
                                                          ┌────────┐   back     END (error)
                                                          │ render │   to draft
                                                          └───┬────┘
                                                              ▼
                                                             END
```

## Nodes

- **validate**: re-validates the pydantic model as a sanity check.
- **compliance**: runs the declarative rules catalogue. Errors short-circuit
  to END; warnings are attached to the state and the flow continues.
- **load_template**: loads markdown + mandatory-clause list for the type.
- **draft**: iterates mandatory clauses, asks the LLM to produce each
  using the concrete terms from the request.
- **review**: checks completeness. Loops back to `draft` if missing,
  up to `max_retries`; otherwise ends with error or advances to render.
- **render**: writes a print-ready PDF with reportlab.

## Layers

```
┌────────────────────────────────────────────────────────┐
│  API layer (FastAPI)                                   │
│    - POST /contracts                                   │
│    - GET /contracts/{filename}                         │
│    - GET /health, /docs, /redoc                        │
└────────────────────────────────────────────────────────┘
                          │ invokes
                          ▼
┌────────────────────────────────────────────────────────┐
│  Agent layer (LangGraph)                               │
│    - validate → compliance → load_template → draft     │
│      → review → render                                 │
└────────────────────────────────────────────────────────┘
                          │ uses
                          ▼
┌────────────────────────────────────────────────────────┐
│  Services layer                                        │
│    - LLMClient (mock / Anthropic / OpenAI)             │
│    - TemplateLoader                                    │
│    - PDFBuilder (reportlab)                            │
│    - ComplianceValidator (declarative rules)           │
└────────────────────────────────────────────────────────┘
                          │ reads
                          ▼
┌────────────────────────────────────────────────────────┐
│  Models (pydantic)                                     │
│    - ContractRequest (freelance / nda / labor)         │
│    - FreelanceTerms, NDATerms, LaborTerms              │
│    - Party, DraftedClause                              │
└────────────────────────────────────────────────────────┘
```

## Key design decisions

- **pydantic models as single source of truth.** All input is validated
  at construction time (date ranges, currency length, fee > 0, labor
  hours, trial period, per-type required sub-objects). The graph never
  sees ill-formed data.
- **Declarative compliance rules.** Rules are simple functions that
  produce `ComplianceIssue` objects. Adding a new rule is one line;
  adding a whole new contract type is four.
- **LLM abstraction with mock fallback.** The repo runs with zero API
  keys. Swapping providers is an env var change.
- **Explicit retries on review.** LLMs miss things. Rather than hide
  that in one opaque call, the graph loops and logs missing clauses,
  which makes failures debuggable and testable.
- **Stateless nodes, injected dependencies.** `NodeFactory` holds
  service clients in closure. State stays serializable, nodes stay
  easy to unit-test.
- **Structured logging.** Every node emits INFO/WARNING/ERROR lines,
  which makes production runs observable without extra tooling.

## Adding a new contract type

1. Create a pydantic terms model in `src/models/contract.py`.
2. Add the type to `MANDATORY_CLAUSES` in `src/services/templates.py`.
3. Drop a markdown template in `src/templates/`.
4. Extend `_clause_prompt` in `src/agent/nodes.py`.

No graph changes required.

## Extending the pipeline

- **Human-in-the-loop**: LangGraph checkpointer can persist state and
  pause the graph before `render`. A human operator reviews and resumes.
- **Legal-review node**: score drafts against a risk rubric between
  `review` and `render`.
- **HTML-to-PDF**: swap reportlab for weasyprint for richer styling.
- **Observability**: LangSmith tracing is opt-in via env vars.
