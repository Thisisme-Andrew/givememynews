# givememynews

Single-user email news digest — fetch, dedupe, rank, summarize, and deliver a personalized briefing on a schedule.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/) [![SerpAPI](https://img.shields.io/badge/Search-SerpAPI-0EA5E9?style=for-the-badge)](https://serpapi.com/) [![uv](https://img.shields.io/badge/Tooling-uv-DE5FE9?style=for-the-badge)](https://github.com/astral-sh/uv) [![Status](https://img.shields.io/badge/Status-Phase%201-F59E0B?style=for-the-badge)](#development-status)

## Overview

**givememynews** is a lightweight pipeline that emails a daily (or configurable-interval) digest of news matching your interests. It pulls articles via SerpAPI (and later RSS), removes duplicates, ranks them, summarizes them with an LLM, and sends a personalized email.

The project is designed as both a **personal tool you actually use** and a **portfolio piece** that shows thoughtful, cost-aware use of SerpAPI — caching, per-run query caps, and measured search strategies rather than burning credits.

## Why This Project

News digests are easy to overbuild (dashboards, multi-user auth, agent frameworks) and easy to underbuild (one giant LLM prompt, no dedup, no cost controls). This project aims for the middle:

- a deterministic pipeline of small, testable stages
- credit-aware search (cache by query + date, RSS where free, lookback with overlap)
- structured LLM summaries with citation validation
- scheduled delivery without running a server (GitHub Actions)
- a foundation that can later grow into a read-only Q&A agent over past briefings

## Pipeline

```text
fetch → normalize → dedupe → enrich → rank → summarize → validate → render → send
```

Each stage takes data in and returns data out so it stays testable and later usable as an agent tool. Intermediate results are meant to be persisted so a failure at the LLM or email step can resume without repeating searches.

The pipeline is independent of the scheduler: the same entry point should run from the CLI, GitHub Actions, Docker, or a VM.

## Development Status

Current scope is **Phase 1** (local working core) from [`docs/development_roadmap.md`](docs/development_roadmap.md). Full design notes live in [`docs/development_plan.md`](docs/development_plan.md).

| Phase | Focus | Status |
|---|---|---|
| 0 | Accounts and API setup | In progress |
| 1 | Local core: config, SerpAPI, dedupe, summarize, dry-run email | In progress |
| 2 | Automated delivery (RSS, hosted DB, Resend, GitHub Actions) | Planned |
| 3 | Intelligence layer (clustering, outlets, better ranking) | Planned |
| 4 | Search-quality benchmark (portfolio centerpiece) | Planned |
| 5 | Agent layer over stored articles | Deferred until core is reliable |

## Planned Repository Structure

```text
givememynews/
├── src/givememynews/
│   ├── cli.py                 # Typer CLI (run, preview, send, --dry-run)
│   ├── config/                # Pydantic models + YAML loader
│   ├── providers/             # SearchProvider, SerpAPI, RSS
│   ├── pipeline/              # normalize, dedupe, rank, summarize, validate
│   ├── db/                    # SQLAlchemy models and session
│   ├── render/                # Jinja2 templates + email send
│   └── eval/                  # search benchmark (phase 4)
├── tests/
│   └── fixtures/              # recorded SerpAPI responses (no live API in tests)
├── config/
│   ├── config.example.yaml
│   └── outlets.yaml
├── .github/workflows/
│   └── briefing.yml           # scheduled digest (phase 2)
├── docs/
│   ├── development_plan.md
│   └── development_roadmap.md
├── .env.example
├── pyproject.toml
└── README.md
```

Entry point (once wired): `givememynews run --config config/config.yaml` (with `--dry-run` writing the email to local HTML).

## Setup

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)
- A [SerpAPI](https://serpapi.com/) key
- An LLM API key (Anthropic by default)

### Install

```bash
git clone https://github.com/<you>/givememynews.git
cd givememynews
uv sync
```

### Configure

```bash
cp .env.example .env
# Edit .env with real keys — never commit .env
```

| Variable | Purpose |
|---|---|
| `SERPAPI_API_KEY` | Google News / search via SerpAPI |
| `ANTHROPIC_API_KEY` | LLM summarization |
| `DATABASE_URL` | Local SQLite by default (`sqlite:///./givememynews.db`) |

Config for topics, outlets, delivery, and search limits will live in YAML (validated with Pydantic). Illustrative shape:

```yaml
user:
  timezone: "Asia/Tokyo"

delivery:
  frequency: "daily"
  times: ["07:00"]
  email: "me@example.com"

briefing:
  max_articles: 15
  summary_length: "medium"
  group_by_topic: true

topics:
  - name: "Artificial Intelligence"
    priority: 1
    keywords: ["AI agents", "LLM developments"]

sources:
  - name: "Reuters"
    enabled: true

search:
  lookback_hours: 24
  overlap_hours: 3
  max_queries_per_topic: 5
  max_results_per_query: 20
  max_queries_per_run: 30

ai:
  provider: "anthropic"
  article_summary_length: 150
```

### Develop and test

```bash
uv run pytest
uv run ruff check . && uv run ruff format .
```

Tests use **recorded fixtures**. They never call SerpAPI or an LLM.

## Cost Awareness

API credits are the real budget. Mitigations baked into the design:

| Driver | Mitigation |
|---|---|
| SerpAPI credits | Cache by query + date, per-run query caps, RSS for supported outlets, overlap-window search |
| LLM tokens | Small model for routine summaries, cap article count, prefer snippets before full text |
| Email | Negligible at one recipient |
| Compute | GitHub Actions free minutes; runs should take only a minute or two |

Ask before running anything that spends API credits or sends email.

## Tech Stack

- **Language / tooling:** Python 3.11+, `uv`, `ruff`, `pytest`
- **CLI:** Typer
- **Config:** YAML + Pydantic; secrets in env / `.env`
- **Search:** SerpAPI (Google News; `site:` filters); RSS via `feedparser` later
- **Dedup:** URL normalization + title similarity (`rapidfuzz`)
- **Summarization:** Anthropic SDK (or swap), structured JSON validated with Pydantic
- **Email:** Jinja2 templates + Resend (phase 2)
- **Storage:** SQLAlchemy (local SQLite first; hosted Postgres later)
- **Scheduling:** GitHub Actions cron (phase 2)

## Explicitly Deferred

Redis/Celery/Kubernetes, multi-user auth, Next.js dashboard, FastAPI, pgvector, LangGraph, Sentry, Playwright/headless browsers, and local ML models stay out until a concrete need appears. See plan section 12 and the roadmap deferred table.

## Portfolio Notes

From a portfolio perspective, this project is meant to demonstrate:

- measured SerpAPI usage with caching and budgets
- a clean multi-stage news pipeline rather than a monolith prompt
- citation-checked LLM summaries over untrusted article content
- a path from scheduled digest → search benchmark → optional agent tools on the same data

Phase 4 (search-quality benchmark) is the intended centerpiece: labeled queries, strategy comparison, precision/cost metrics, and honest limitations in this README.

## Future Improvements

- finish Phase 1 dry-run email from real SerpAPI fixtures
- add RSS and scheduled delivery (Phase 2)
- event clustering and multi-outlet presentation (Phase 3)
- publish reproducible search benchmarks (Phase 4)
- read-only Q&A over stored briefings with validated citations (Phase 5)
