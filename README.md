# Aged Care Digital Readiness Assessment

A working digital-maturity self-assessment tool for smaller aged care and
community care providers. It asks a structured set of questions across five
domains, scores maturity per domain and overall, and produces a **prioritised
improvement roadmap** separating quick wins from longer-term work.

> Catalogue reference: Academic Project 28 (MICT Academic), by Md Shohrab Hossen Niaz.

## What it does

Smaller aged/community care providers often know they need to improve their
digital systems, privacy, cyber security, reporting, and staff capability, but
don't know where to start. This tool gives them a concrete starting point:

- A **questionnaire** grouped into five domains:
  1. Digital Systems & Infrastructure
  2. Data Handling & Privacy
  3. Staff Workflows & Capability
  4. Cyber Security Controls
  5. Reporting & Governance
- Each question is answered on a 0–4 **maturity scale** (Not started → Optimised).
- The engine computes **weighted maturity scores** per domain and overall,
  flags domains below a readiness threshold as **gaps**, and generates a
  **prioritised roadmap** (quick wins = high impact / low effort first, then
  strategic items).
- Results are available through an **interactive web app** or a **CLI** that can
  emit JSON and Markdown reports.

The questions are derived from publicly available frameworks — the
[ASD Essential Eight](https://www.cyber.gov.au/resources-business-and-government/essential-cyber-security/essential-eight),
[NIST Cybersecurity Framework 2.0](https://www.nist.gov/cyberframework),
the [Privacy Act 1988 Australian Privacy Principles](https://www.oaic.gov.au/privacy/australian-privacy-principles)
and Notifiable Data Breaches scheme, and the Aged Care Quality Standards. Each
question cites its source framework.

## Architecture

```
src/
  framework.py   Parse & validate the YAML assessment framework into dataclasses
  engine.py      Validate responses; weighted scoring; prioritised roadmap
  report.py      Render results as JSON and Markdown
  service.py     AssessmentService facade used by both the CLI and web app
  config.py      Environment-driven settings (no secrets required)
  cli.py         Command-line interface (template / run / sample / version)
  web.py         FastAPI app: questionnaire UI + JSON API
  data/
    framework.yaml          The assessment framework (editable, versioned)
    sample_responses.yaml   Clearly-labelled SYNTHETIC example responses
  templates/     Jinja2 templates for the web UI
tests/           pytest suite (framework, engine, CLI, web)
```

The framework is **data, not code**: edit `src/data/framework.yaml` (or point
`FRAMEWORK_PATH` at your own copy) to change domains, questions, weights, or the
gap threshold without touching the application.

Stack: **Python 3.11+**, **FastAPI** + **Uvicorn** + **Jinja2** for the web app,
**PyYAML** for framework/response parsing, **pytest** for tests, **ruff** for
linting/formatting. All mainstream, widely-supported choices.

## Setup

```bash
git clone https://github.com/shohrabniaz/aged-care-digital-readiness-assessment.git
cd aged-care-digital-readiness-assessment

python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt   # or requirements.txt for runtime only

cp .env.example .env             # optional; no secrets needed
```

## Run

### Web app

```bash
uvicorn src.web:app --reload
# open http://127.0.0.1:8000
```

Fill in the questionnaire and submit to see domain scores and the roadmap.
A JSON API is also available:

- `GET /healthz` – health check
- `GET /api/framework` – the framework as JSON
- `POST /api/assess` – body `{"responses": {"SYS01": 2, ...}}` → scored result

### CLI

```bash
# Run against the bundled synthetic sample
python -m src.cli sample

# Create a blank response template, fill it in, then score it
python -m src.cli template --out my_responses.yaml
python -m src.cli run --responses my_responses.yaml --out output --format markdown
```

Reports are written to `output/assessment_report.json` and
`output/assessment_report.md`.

There are also convenience scripts: `automation/run.sh` (Linux/macOS) and
`automation/run.ps1` (Windows) that install dependencies, run the sample, and
run the tests.

## Test

```bash
pytest           # run the test suite
ruff check .     # lint
ruff format --check .
```

## Deploy

A `Dockerfile` is included. It runs the app as a non-root user with a health
check:

```bash
docker build -t aged-care-readiness .
docker run --rm -p 8000:8000 aged-care-readiness
# open http://127.0.0.1:8000
```

Configuration is via environment variables (see `.env.example`): `APP_HOST`,
`APP_PORT`, `LOG_LEVEL`, `FRAMEWORK_PATH`, `APP_TITLE`. No secrets are required.
The image can be deployed to any container host (Cloud Run, ECS, Fly.io, a VM,
etc.).

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request:

- **ruff** lint + format check
- **pytest** on Python 3.11 and 3.12
- a **Docker build** to confirm the image still builds

## Data & honesty

- `src/data/sample_responses.yaml` is **clearly-labelled synthetic data** for a
  fictional provider ("Sunrise Community Care"). It exists only for demos and
  tests.
- Every report carries a disclaimer. **Figures derived from sample/synthetic
  responses are illustrative only and must never be presented as real-world
  benchmark results.**
- Scores reflect **self-reported** maturity. This is a planning aid, not a
  formal audit, certification, or accreditation.

## Limitations

- Self-assessment only: results are as accurate as the honesty and knowledge of
  whoever answers; there is no evidence capture or verification.
- The framework is an opinionated, right-sized subset of larger standards, not a
  complete control catalogue. It is a starting point, not compliance proof.
- No authentication, persistence, or multi-tenant storage — each assessment is
  stateless. Add a datastore and auth before using it to hold real provider data.
- Not legal or regulatory advice. Providers remain responsible for meeting their
  obligations under the Privacy Act, Aged Care Quality Standards, and any other
  applicable law.

## Portfolio materials

The original design-science portfolio pack is retained alongside the working
software:

- `01_Design/` – design and method notes
- `02_Evaluation/` – evaluation scorecard workbook
- `evidence/` – labelled baseline evidence model
- `Final_Submission/` – report, slides, and appendices

## Licence

MIT (see `pyproject.toml`). Author: Md Shohrab Hossen Niaz.
