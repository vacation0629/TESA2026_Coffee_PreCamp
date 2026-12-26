# AGENTS.md — TESA2026 Coffee (Pre-Camp Repository)

## Project Identity & Scope

This repository (`TESA2026_Coffee_PreCamp`) contains **pre-camp speculation, domain research, architecture prototyping (`v1`–`v3`), early mock simulations, a traffic listener, and the Streamlit telemetry dashboard** prepared *before* the live **TESA Top Gun Rally 2026 (Track 3 — Autonomous Green Robusta Trading Agent)** camp API and rules were finalized.

> **Important for AI assistants:** This repo is **NOT** the live competition trading agent. Code under `src/`, `dashboard/`, `listener/`, `scripts/`, and `analysis/` reflects early pre-camp prototypes and assumptions.

## Related Repositories (Kept Separate)

Two separate Git repositories sit alongside this directory locally and are **ignored** in `.gitignore`:

- **Competition Trading Agent (`Coffee-TESA-starter/`):** Repository `https://github.com/vacation0629/TESA2026_Coffee_Agent` (based on `https://github.com/khthana/Coffee-TESA-starter`, `upstream` remote). This is Team 42's real Track 3 autonomous agent, fallback build (`fallback/`), calibrated offline simulator (`sim/`), match monitor (`tools/watch_match.py`), and sandbox API experiments (`notebooks/api-tests/`).
  - Read-only module overview in this repo: [`outputs/coffee-tesa-python-file-guide.md`](outputs/coffee-tesa-python-file-guide.md).
- **Project Management Kit (`TGR2026-PM-Kit/`):** Based on `https://github.com/pmtgr2026-prog/TGR2026-PM-Kit`. Contains PM templates, daily plans, risk registers, and camp reports.

If a user asks to modify or debug the **live competition agent**, work in `Coffee-TESA-starter/` and read its own `AGENTS.md` first.

## Directory Map

| Path | Purpose |
| --- | --- |
| `Coffee_research/` | Chumphon Robusta coffee quality and processing research notes (PDFs ignored). |
| `precamp/` | Pre-camp Track 3 Q&A transcript and briefing notes. |
| `v1/`, `v2/`, `v3/` | Architecture blueprints, pricing specs, changelogs, and Dashboard v3 docs. |
| `src/` | Early pre-camp agent prototype (`adapters.py`, `agent_loop.py`, `guardrails.py`, `predictors.py`, `stats_engine.py`, `xgb_plugin.py`). |
| `dashboard/` | Streamlit v3 telemetry & bid-planning dashboard (Quick Match + practice flow). |
| `listener/` | Traffic sniffer and capture utilities for monitoring market requests. |
| `scripts/` | Mock market stream generators and semi-random round simulations. |
| `analysis/` | Early Nov 17 market trade analysis scripts, JSON summaries, and Markdown reports. |
| `tests/` | Unit and E2E tests for dashboard loader, matching, practice market, and v3 planner. |
| `outputs/` | Reference documentation (including the Python file guide for `Coffee-TESA-starter`). |

## Common Commands

From the repository root:

```powershell
# Run the Streamlit dashboard (v3)
python -m pip install -r dashboard/requirements-dashboard.txt
python -m streamlit run dashboard/app.py

# Run tests
python -m pytest tests/
```

## Git & Hygiene Rules

- **Never commit** `.env`, `.env.*` (except `.env.example`), `logs/`, `*.jsonl`, `*.ndjson`, `*.pdf`, `handin.zip`, `~$*`, `.ipynb_checkpoints/`, `_qa_report_preview/`, `T42-archive/`, or `outputs/01a1ea58-f2ad-7871-9a95-dcfa96bb09cb/`.
- **Do not remove** `Coffee-TESA-starter/` or `TGR2026-PM-Kit/` from `.gitignore`; they are maintained as separate Git repositories.
