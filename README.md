# TESA2026 Coffee — Pre-Camp Speculation, Research & Preparation

This repository contains the **pre-camp speculation, domain research, architecture prototyping (`v1`–`v3`), telemetry listener, mock market simulation, and Streamlit dashboard** built in preparation for the **TESA Top Gun Rally 2026 (Track 3 — Autonomous Green Robusta Trading Agent)** camp.

> **Note:** Everything in this repository reflects early modeling, assumptions, and tooling developed before the live camp API and competition rules were finalized.

## Related Repositories

Two related Git repositories live alongside this project during local development and are kept separate (ignored in this repo's `.gitignore`):

1. **Competition Trading Agent (`Coffee-TESA-starter`)**
   - Repository: https://github.com/vacation0629/TESA2026_Coffee_Agent
   - Upstream base: https://github.com/khthana/Coffee-TESA-starter
   - Contains the live Track 3 autonomous trading agent, fallback build, offline simulator (`sim/`), and sandbox API experiments (`notebooks/api-tests/`).
   - See [outputs/coffee-tesa-python-file-guide.md](outputs/coffee-tesa-python-file-guide.md) for a guide to its Python modules.

2. **Project Management Kit (`TGR2026-PM-Kit`)**
   - Upstream base: https://github.com/pmtgr2026-prog/TGR2026-PM-Kit
   - Contains PM templates, daily plans, risk registers, and camp reports.

## Repository Structure

| Path | Description |
| --- | --- |
| `Coffee_research/` | Domain research notes on Chumphon Robusta coffee quality and processing (raw PDFs ignored). |
| `precamp/` | Pre-camp Track 3 Q&A transcript and briefing notes. |
| `v1/`, `v2/`, `v3/` | Architecture blueprints, pricing engine specs, changelogs, and Dashboard v3 documentation. |
| `src/` | Early agent prototype modules (adapters, guardrails, predictors, stats engine, XGBoost plugin). |
| `dashboard/` | Streamlit telemetry & bid-planning dashboard (v3 Quick Match and practice flow). |
| `listener/` | Traffic sniffer and capture utilities for monitoring market requests. |
| `scripts/` | Mock market stream generators and semi-random round simulations. |
| `analysis/` | Early market trade analysis scripts, JSON summaries, and Markdown reports. |
| `tests/` | Unit and end-to-end tests for the dashboard loader, matching, practice market, and v3 planner. |
| `outputs/` | Reference documentation, including the [Coffee TESA Python file guide](outputs/coffee-tesa-python-file-guide.md). |
