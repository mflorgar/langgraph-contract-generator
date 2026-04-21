# LangGraph Contract Generator

![CI](https://github.com/mflorgar/langgraph-contract-generator/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Multi-step contract generation pipeline built with **LangGraph**. Takes a
typed `ContractRequest`, runs it through declarative compliance rules,
drafts every mandatory clause with an LLM, verifies the draft, renders a
PDF, and exposes the whole thing as a REST API.

The repo is framework-first: the LLM is mocked by default so it runs
out of the box without API keys. Real providers (Anthropic, OpenAI)
are plugged in via environment variables without touching the graph.

## Why this repo

Real use case I've implemented at [Abeeflow](https://github.com/mflorgar):
clients needed contract generation by modality (freelance, NDA, labor)
with dynamic templates and declarative clause validation. This repo
distills the architecture into a reference implementation production
teams can extend.

## Stack

- [LangGraph](https://langchain-ai.github.io/langgraph/) for the state machine
- [pydantic](https://docs.pydantic.dev/) for typed input validation
- [FastAPI](https://fastapi.tiangolo.com/) for the REST API + auto-generated OpenAPI docs
- [reportlab](https://docs.reportlab.com/) for PDF rendering
- [LangChain](https://python.langchain.com/) for LLM abstractions
- Optional tracing via LangSmith
- Python 3.10+, Pytest for **23** end-to-end + unit tests
- GitHub Actions CI across Python 3.10 / 3.11 / 3.12

## Architecture

```
validate → compliance → load_template → draft → review
                                                  │
                                   ┌──────────────┼─────────────┐
                                   ▼ ok           ▼ missing     ▼ exhausted
                                 render        back to draft    error → END
                                   │
                                   ▼
                                  END
```

The **compliance** node runs a catalogue of declarative rules over the
request (e.g. NDA duration, weekly labor hours, payment terms, duplicate
parties) and returns errors + warnings. Errors stop the pipeline;
warnings are attached to the response. Full design notes in
[`docs/architecture.md`](docs/architecture.md).

## Supported contracts

| Type       | Mandatory clauses |
|------------|-------------------|
| Freelance  | OBJETO · DURACIÓN · HONORARIOS Y FORMA DE PAGO · CONFIDENCIALIDAD · PROPIEDAD INTELECTUAL · JURISDICCIÓN · FIRMAS |
| NDA        | OBJETO · INFORMACIÓN CONFIDENCIAL · OBLIGACIONES DE LA PARTE RECEPTORA · DURACIÓN · JURISDICCIÓN · FIRMAS |
| Labor      | OBJETO · DURACIÓN Y PERÍODO DE PRUEBA · JORNADA LABORAL · RETRIBUCIÓN · VACACIONES Y PERMISOS · CONFIDENCIALIDAD · EXTINCIÓN · LEGISLACIÓN APLICABLE · FIRMAS |

Adding a new type takes four small steps, documented in
[`docs/architecture.md`](docs/architecture.md).

## Quick start

```bash
git clone https://github.com/mflorgar/langgraph-contract-generator.git
cd langgraph-contract-generator
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

Expected output (structured logging):

```
22:11:30 INFO  agent.nodes | validate: ok (freelance)
22:11:30 INFO  agent.nodes | compliance: 0 errors, 0 warnings
22:11:30 INFO  agent.nodes | load_template: 7 mandatory clauses
22:11:30 INFO  agent.nodes | draft: produced 7 clauses
22:11:30 INFO  agent.nodes | review: all mandatory clauses present
22:11:30 INFO  agent.nodes | render: wrote output/freelance_contract.pdf
```

Sample outputs are committed to [`examples/`](examples/) so you can
preview the rendered PDFs without running any code.

## Run as REST API

```bash
uvicorn src.api:app --reload
```

Then hit:

- `GET /health` → healthcheck
- `POST /contracts` → create a contract, returns metadata + download URL
- `GET /contracts/{filename}` → download the generated PDF
- `GET /docs` → interactive OpenAPI (Swagger UI)
- `GET /redoc` → alternative docs

Example curl for a freelance contract:

```bash
curl -X POST http://localhost:8000/contracts \
  -H 'Content-Type: application/json' \
  -d '{
    "contract_type": "freelance",
    "parties": [
      {"full_name": "Jane Doe", "id_number": "12345678A", "role": "Contratista"},
      {"full_name": "Acme S.L.", "id_number": "B87654321", "role": "Cliente"}
    ],
    "freelance": {
      "scope": "Desarrollo de software a medida",
      "start_date": "2026-05-01",
      "end_date": "2026-06-30",
      "fee_amount": 5000
    }
  }'
```

## Compliance rules (sample)

| Rule                                | Severity | Applies to  |
|-------------------------------------|----------|-------------|
| NDA duration > 5 years              | error    | NDA         |
| Freelance payment terms > 60 days   | warning  | Freelance   |
| Labor weekly hours > 40             | error    | Labor       |
| Labor trial period > 180 days       | error    | Labor       |
| Fixed-term labor without end_date   | error    | Labor       |
| Duplicate parties by name           | error    | All         |

Rules are declarative and live in
[`src/compliance/rules.py`](src/compliance/rules.py). Adding a new rule
means appending to the relevant `_rules_*` function. The graph does
not change.

## Tests

```bash
pytest
```

23 tests covering: end-to-end flow for the 3 contract types, individual
node behavior, compliance rules, API endpoints, retry loop and invalid
inputs.

## Plugging in real LLM providers

Set the following in your `.env`:

```env
LLM_PROVIDER=anthropic          # or openai
ANTHROPIC_API_KEY=sk-ant-...
```

Uncomment the optional dependencies in `requirements.txt` and
reinstall. The graph does not change.

## Tracing (optional, LangSmith)

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=langgraph-contract-generator
```

## Project layout

```
langgraph-contract-generator/
├── src/
│   ├── agent/           # LangGraph state machine (graph, nodes, states)
│   ├── models/          # pydantic request/output models
│   ├── services/        # LLM client, template loader, PDF builder
│   ├── compliance/      # Declarative legal rules
│   ├── api/             # FastAPI app (server + schemas)
│   ├── templates/       # Markdown templates per contract type
│   ├── logging_config.py
│   └── main.py          # CLI demo
├── tests/               # 23 tests (unit + integration + API)
├── docs/
├── examples/            # Sample generated PDFs
├── .github/workflows/   # CI pipeline
├── .env.example
├── requirements.txt
└── README.md
```

## Roadmap

- [ ] Human-in-the-loop checkpoint before rendering (LangGraph checkpointer)
- [ ] Dockerfile + multi-stage build
- [ ] HTML-to-PDF rendering with weasyprint for richer styling
- [ ] More contract types (distribution, licensing, service agreement)
- [ ] Metrics (Prometheus) on top of the structured logs

## License

MIT - see [LICENSE](LICENSE).

---

Built by [Maria Flores](https://github.com/mflorgar).
