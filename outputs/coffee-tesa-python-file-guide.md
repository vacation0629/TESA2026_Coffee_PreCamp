# Coffee TESA Python file guide

The `Coffee-TESA-starter` directory contains the market agent, a fallback build, an offline simulator, and the scripts used to collect and analyze earlier runs. This guide covers all 135 project `.py` files visible in that directory, including experiment scripts and snapshots. Paths in the tables are relative to `Coffee-TESA-starter`.

## How the live agent fits together

```mermaid
flowchart LR
    Entry[main.py] <--> Client[market.py]
    Client <--> Server[Market API]
    Entry --> Appraisal[appraisal.py]
    Entry --> Strategy[strategy.py]
    Entry --> Memory[memory.py]
    Strategy --> Appraisal
    Strategy --> Memory
    Strategy <--> Practice[practice.py]
    Strategy --> LLM[llm.py]
    LLM <--> Gateway[LLM gateway]
    Entry --> Logs[Local logs]
    Memory --> Logs
    Logs --> Watcher[tools/watch_match.py]
```

1. `main.py` loads `.env` before importing strategy, so module-level defaults such as `PRICING_MODE` can pick up the file's values. An already-set process environment variable takes precedence. The agent fetches the published calendar and valuation rules, then polls the server for the current phase, lots, requests for quotation (RFQs), offers, and last results.
2. When the lot samples change, `main.py` creates a new game context. It estimates each lot's True Value (TV) in baht/kg and opens or creates the game-specific memory file. During `APPRAISAL`, it builds and submits appraisals when the server reports they are pending.
3. When a round opens, `main.py` saves results from the previous cleared round and checks for an existing offer from this round. It passes state and a `Context` to `strategy.decide()`. The context carries rules, calendar, estimated lot values, random generator, memory, optional LLM client, time remaining, and decision notes.
4. `strategy.py` returns offers with `rfq_id`, `lot_id`, `kg`, and `price_per_kg`. `main.py` first submits a batch, then attempts individual offers if the batch call raises `MarketError`. When the market closes it records standings and leaderboard placement, and reads the reveal endpoint for a sandbox game.

## Main package and operator tools

| File | What it uses and interacts with |
| --- | --- |
| `main.py` | Live entry point. Reads `.env`, owns the phase loop, calls `Market`, `appraisal`, `Memory`, `strategy`, and the optional `LLM` client. Uses server `seconds_left` to pace polling. `--forever` keeps polling after a closed game. `--advance` requests phase advances when the server identifies the game as sandbox. Writes the decision, run configuration, LLM usage, lot, and placement JSONL files. |
| `market.py` | HTTP boundary. Uses a synchronous `httpx.Client` with Bearer team authentication. Wraps `GET /v1/state`, `GET /v1/calendar`, `POST /v1/appraisals`, `POST /v1/offers:batch`, and `POST /v1/offers`. `call()` also handles other routes requested by callers. It spaces request starts by at least 0.25 seconds, turns failures into `MarketError`, and delays the next request on a 429 using the server's retry information. It checks the shape of state, calendar, and batch receipts. |
| `appraisal.py` | Local valuation calculations. Consumes `rules` from the calendar and `defect_pct`, `moisture_pct`, and `screen` from lot measurements. `true_value()` applies the published base price, defect grade, moisture adjustment, and screen factor. `estimate_lots()` uses that formula by default, with a weighted uncertainty estimate when `APPR_HEDGE=1`. `appraisal_items()` returns the JSON rows `main.py` sends. The simulator and research scripts also import the calculations. |
| `strategy.py` | Round decisions. Combines state, calendar, estimated lot values, and memory to build eligible lot/RFQ pairs and decide how many bags to sell. Models buyer ceilings, fill rates, stock pressure, later festival demand, and evidence from previous outcomes. Its normal path combines any LLM plan with rule-generated offers, passes the plan through `guard()`, and may add a small price test. It delegates enabled practice rounds to `practice.py`. |
| `practice.py` | Practice round decision path. Uses available bags, round capacity, current RFQs, estimated lot values, the spec helpers in `strategy.py`, and prior practice outcomes in `Memory`. It first proposes small offers to measure buyer price limits or clearing ranges, then uses remaining slots to test borderline specs. It tracks already-tested lot/spec combinations and returns ready-to-submit offer dictionaries to `strategy.py`. |
| `memory.py` | Local JSON persistence and feedback. Stores proposals enriched with buyer, spec, and markup, then joins market clear results using offer ID where available or lot/RFQ for legacy records. Deduplicates clears by round kind and ID and writes through a temporary file. `strategy.py` consumes its observations, the LLM prompt uses its recent summary, and the watcher reads the saved memory snapshots. `Memory(None)` keeps simulation history in memory. |
| `llm.py` | Gateway adapter built on `openai.OpenAI`. Sends system text, round context, and a JSON schema to Chat Completions. Caps request timeout at the smaller of the configured timeout and the caller's round budget. Removes thinking wrappers and Markdown fences before parsing and rejects truncated or unusable responses. Returns a dictionary or `None` and exposes usage and error fields for logging. |
| `pack.py` | Submission utility. Recursively builds `handin.zip` from the agent directory, including logs and excluding `.env` credentials files, virtual environments, Git metadata, and other configured classes of files. Applies the per-file and archive size limits. `--send` separately loads market credentials and uploads the ZIP with `POST /v1/handin` via `httpx`. |
| `tools/watch_match.py` | Local monitoring utility. Reads decisions, run config, LLM usage, lot snapshots, placement, and memory. Reports conditions such as stalled rounds, repeated errors, unexpected offer outcomes, and unusual LLM use. `--replay` processes saved logs, while the default mode keeps polling the log directory. Its timing and festival defaults affect how it interprets logs. |

### How prices and quantities become API offers

- `extract_hypotheses()` and `proven_bounds()` interpret accepted or rejected offers as evidence about buyer compatibility and lot quality. When enabled, the revaluation path uses those bounds with the appraisal formula to adjust the trading TV.
- `candidates()` enumerates eligible lot/RFQ pairs. `sell_budget()` and the festival helpers decide how much stock to offer now or hold for later. `round_markups()` combines stock pressure with buyer price levels by default. `PRICING_MODE=time` selects the round-based decay curve.
- `llm_plan()` presents at most 12 candidates plus round and capacity information and recent market results. The model returns candidate indices, bag counts, markup suggestions, and a short reason. The strategy reserves five seconds of the server's remaining time for submission. In default pressure mode, `guard()` recalculates the final markup from rule-based prices and observed ceilings.
- `guard()` checks lot and RFQ availability, observed spec failures, duplicates, each RFQ's demand, and team round capacity. It converts bag quantities to kilograms, clips them to the remaining constraints, then applies the effective valuation and markup to produce the actual price in baht/kg. Practice offers returned directly from `practice_plan()` apply their own slot, stock, and RFQ capacity checks.

### Files passed between the live agent and the watcher

| File | Information it holds |
| --- | --- |
| `logs/decisions.jsonl` | Phase and round events, decision source, proposed offers, accepted submission count and kilograms, decision timing, notes, and errors. |
| `logs/memory-<market>-<game>.json` | Per-game sent proposals with buyer context and cleared-round results with observations. The game tag comes from the lot IDs and samples. |
| `logs/run_config.jsonl` | One configuration snapshot per agent start with market and gateway hosts, LLM settings, and selected strategy settings. |
| `logs/llm_usage.jsonl` | Per-round prompt, completion, and total tokens, whether the gateway was called, error summaries, and rolling call counts. |
| `logs/lots.jsonl` | Sample measurements, total lot weights, and the initial TV estimates for each game. |
| `logs/placement.jsonl` | The team's leaderboard position, standings, and available sandbox reveal and score data when a game ends. |

Two details matter when reading these records. `main.py` logs the planned offer bodies and passes them to `Memory.record_sent()`, while the `n` and `kg` fields come from successful submission responses. Use cleared `my_offers` when you need settled offers and fills. The batch fallback also catches all `MarketError` values, including transport failures. A fallback event by itself does not establish that the market rejected every offer in the original batch.

## Fallback build

`fallback/main.py` is a separate entry point that uses sibling modules in `fallback/`. It deliberately resolves `.env` and `logs/` from the parent directory, so both live builds share market settings and persisted history. The source comparison found four byte-identical helper files and three different files.

| File | What it uses and interacts with |
| --- | --- |
| `fallback/main.py` | Runs the same live loop against the market and gateway using the earlier sibling strategy and practice planner. Uses the parent project's `.env`, memory, and logs. |
| `fallback/strategy.py` | Earlier pricing and lot-selection implementation. Reads the same market state and memory and uses an earlier spec-probe eligibility path. The current build has additional proven-bound and trading revaluation logic. |
| `fallback/practice.py` | Earlier practice planner. Uses the fallback strategy's spec checks and its own spec-closeness helper to pick tests from the lot and RFQ state. |
| `fallback/appraisal.py` | Byte-identical copy of the market-rule valuation and appraisal payload builder. |
| `fallback/llm.py` | Byte-identical copy of the OpenAI-compatible client, JSON parser, and usage tracking. |
| `fallback/market.py` | Byte-identical copy of the `httpx` market adapter and error handling. |
| `fallback/memory.py` | Byte-identical copy of the local memory and market result join. |

## Offline simulation

The simulator calls strategy with synthetic market state and an in-memory `Memory`. It models competitors, hidden lot quality, practice and scoring rounds, clearing, and salvage. The simulated agent context has no LLM client. Batch entry points vary seeds, market configurations, and strategy settings and summarize the results they generate locally.

| File | What it uses and interacts with |
| --- | --- |
| `sim/__init__.py` | Empty package initializer for imports and `python -m sim.…` entry points. |
| `sim/market_sim.py` | Simulation engine. Uses `appraisal`, `strategy`, and `Memory(None)` and produces API-shaped state and clears. Generates lots, buyer RFQs, and competitor offers from `SimConfig` and a seed. Filters offers by true quality and buyer ceiling, ranks eligible offers, settles fills, and returns performance ratio, ranking, round results, lot details, and notes. Can load a second strategy partway through a run for a switch rehearsal. |
| `sim/validate.py` | Runs Day 18 games across seeds, compares simulated results with `sim/targets_day18.json`, and writes `sim/validation_report.md` or the specified output. |
| `sim/experiments.py` | Reads selected local tuning settings and runs paired Day 18 and Day 20 comparisons using the same seeds. Writes `sim/experiments_report.md` with aggregate results and paired changes. |
| `sim/paired_build.py` | Runs controlled seeds across competitor, festival, and lot configurations. Saves per-seed JSON in `sim/paired/` and compares two saved build labels. Also supplies configuration helpers to scratch experiments. |
| `sim/robustness.py` | Runs a paired grid across competitor mixes, festival strengths, lot setups, and strategy overrides. Aggregates trial performance and market behavior into `sim/robustness_report.md`. |
| `sim/regime_tuning.py` | Compares grids for `FILL_EST`, `SELL_PACE`, and `STEP_UP` on matched seeds. Groups games by the baseline agent's early sell-through and records results in `sim/paired/regime_rows.json`. |

## Recorded API experiments and reports

The four `run_t42_api.py` copies are historical, standalone sandbox runners built on `urllib.request`. They implement their own pricing and valuation, send market writes, and collect request logs, decisions, a run summary, and a Markdown report in each run directory. Their report scripts operate on the saved evidence.

| File | What it uses and interacts with |
| --- | --- |
| `notebooks/api-tests/T42-20261117-233917/run_t42_api.py` | Original dated T42 run. Calls sandbox reset, version, profile, calendar, state, appraisal, batch offers, standings, leaderboard, and reveal. Writes `api-events.jsonl`, `decisions.jsonl`, `run-summary.json`, and `full-run-report.md`. |
| `notebooks/api-tests/T42-20261117-233917/verify_market_api.py` | Exercises documented sandbox reads and an offer lifecycle including changes and cancellation, and records the results in `api-verification.jsonl`. Running it can change sandbox offers. |
| `notebooks/api-tests/T42-20261117-233917/write_api_notes.py` | Joins captured traffic, verifier results, and trading decisions to write `market-api-notes.md` and supplement the full report. |
| `notebooks/api-tests/T42-repeat-02/run_t42_api.py` | Repeat 02 copy of the standalone T42 sandbox runner. Uses market state and its own rules to appraise and submit offers, and writes its own traffic, decisions, and settlement report. |
| `notebooks/api-tests/T42-repeat-03/run_t42_api.py` | Repeat 03 copy. Uses the same API sequence and collects its evidence under `T42-repeat-03`. |
| `notebooks/api-tests/T42-repeat-04/run_t42_api.py` | Repeat 04 copy. Uses the same API sequence and collects its evidence under `T42-repeat-04`. |
| `notebooks/api-tests/T42-repeat-04/recover_interrupted_run.py` | Rebuilds the interrupted game's observed summary and report from the API and decision JSONL files on disk. |
| `notebooks/api-tests/day18-practice/run_practice.py` | Standalone recorder and trader for one Day 18 practice game. Reads market state and calendar, generates appraisals and offers, records request traffic and decisions, and saves the observed game summary. Contains a sandbox reset path. |
| `notebooks/api-tests/day18-practice/write_day18_observations.py` | Processes saved Day 18 states, clears, offers, and calendar rules. Writes buyer and capacity evidence to `day18-rfq-evidence.csv` and `day18-observations.md`. |
| `notebooks/api-tests/price-model/analyze_rfq_ranges.py` | Combines cleared RFQ prices from the T42 API log and two historical browser captures. Writes `rfq-market-prices.csv` and `rfq-range-analysis.md`. |
| `notebooks/api-tests/price-model/fit_price.py` | Fits and scores price forecasts using recorded RFQ results and decisions. Uses Matplotlib for `price-trends.png` and writes a forecast JSON and `price-model-report.md`. |
| `notebooks/api-tests/price-model/plot_appraisal_trades.py` | Reads run summaries and uses Matplotlib to plot submitted appraisal values against trade prices by lot and by round. |
| `notebooks/api-tests/price-model/plot_market_buy_ranges.py` | Joins submitted appraisals in API logs with cleared RFQs in run summaries and renders a comparison PNG per run. |
| `notebooks/api-tests/update_run_conclusion.py` | Synthesizes completed runs from recorded submissions, cleared sales, and price-model outputs. Compares sale value with the appraised value of the same weight and updates `run-conclusion.md`. |

## Scratch diagnostics

| File | What it uses and interacts with |
| --- | --- |
| `scratch/analyze_last_game.py` | Reads the latest game from `logs/decisions.jsonl` and matching memory snapshots for a local run analysis. |
| `scratch/analyze_regression.py` | Reads a decision JSONL file and prints offer quantities, prices, implied markups, and buyer notes by round. |
| `scratch/breakdown_server_tokens.py` | Sends progressively larger requests through `openai.OpenAI` to the configured gateway to isolate token costs from the request, system prompt, and schema. |
| `scratch/check_current_tokens.py` | Reads recent decision rows and prints recorded token usage for the active match. |
| `scratch/check_r1_doichaang.py` | Reads a specific sandbox memory file and inspects first-round Doi Chaang observations. |
| `scratch/check_spec_mismatch.py` | Reads the opening rounds of a sandbox memory file to inspect spec rejection outcomes. |
| `scratch/explain_values.py` | Computes example TVs from hard-coded grade, moisture, and screen values to explain a steep valuation change. |
| `scratch/get_token_breakdown.py` | Scans token notes in `logs/decisions.jsonl` and prints recent breakdowns and a match total. |
| `scratch/inspect_above_limit.py` | Prints `ABOVE_LIMIT` observations from a particular sandbox memory snapshot. |
| `scratch/inspect_game506.py` | Selects a memory file with a glob and prints its per-round results. |
| `scratch/inspect_last_run_details.py` | Reads and compares the last two local memory snapshots. |
| `scratch/test_brake_accel.py` | Uses NumPy to explore candidate price dampening and acceleration schedules with synthetic inputs. |
| `scratch/test_compact_system.py` | Sends a reduced system prompt to the configured gateway and prints actual token use from the response. |
| `scratch/test_decay_curves.py` | Calculates example price-decay curves locally over a fixed round count. |
| `scratch/test_delta_start.py` | Prints alternative starting markup offsets using an example price-decay curve. |
| `scratch/test_dynamic_echo.py` | Simulates an `EchoTracker` adjusting prices after strong or weak outcomes. |
| `scratch/test_echo_engine.py` | Exercises a standalone pricing feedback impulse with synthetic outcomes. |
| `scratch/test_echo_integration.py` | Uses mock memory and context to examine how an outbid or low-price sale affects later rounds. |
| `scratch/test_full_compact.py` | Builds a compact candidate prompt from strategy settings and calls the configured gateway directly to measure timing and token use. |
| `scratch/test_hybrid_curve.py` | Computes the example two-stage price-decay curve locally. |
| `scratch/test_hypothesis_engine.py` | Uses `appraisal` and `strategy` fixtures to explore appraisal smoothing, probe eligibility, and candidate demotion. It refers to an older strategy interface. |
| `scratch/test_probe_filter.py` | Exercises local copies of spec checks with borderline and clearly ineligible example lots. |
| `scratch/test_prompt_live.py` | Builds a Round 2 prompt from local strategy settings and sends it to the configured LLM through `LLM.ask_json()`. |
| `scratch/test_r7_live.py` | Builds a late-round prompt for a sharper price drop and sends it to the configured LLM through `LLM.ask_json()`. |
| `scratch/tune_steps.py` | Calculates round-by-round price step sizes for selected decay parameters. |
| `scratch/verify_strategy.py` | Imports `strategy` and prints round-by-round markup behavior for example inputs. |

## Scratch orchestration and analysis

| File | What it uses and interacts with |
| --- | --- |
| `scratch/orchestrator/ab_runner.py` | Runs alternating pricing variants in the sandbox using the main agent modules. Resets and advances games, submits appraisals and offers, and saves JSONL results and per-game memory, notes, and reveal data. Can call the configured LLM. |
| `scratch/orchestrator/ablate.py` | Uses `sim.market_sim` and `sim.paired_build` to isolate strategy changes under fixed seeds and save per-variant comparisons. |
| `scratch/orchestrator/appraisal-test/backtest.py` | Reads prior sandbox reveals and published rules, recomputes estimates with `appraisal.estimate_lots()`, and compares them with stored appraisals. |
| `scratch/orchestrator/batch_report.py` | Reads the rehearsal copy's decision, placement, and LLM JSONL files and summarizes repeated sandbox runs. |
| `scratch/orchestrator/continuous.py` | Checks sandbox availability via `httpx` and launches `e2e_launch.py` repeatedly until its stop time. |
| `scratch/orchestrator/e2e_launch.py` | Runs the copied agent against sandbox credentials from `.env.sandbox` and strategy settings from `.env`. Resets games, can advance phases, and instruments market calls to write `rate_summary.json`. |
| `scratch/orchestrator/exp-01/analyze.py` | Aggregates the first experiment's saved game results, clear data, and lot/spec compatibility across runs. |
| `scratch/orchestrator/limit-test/limit_test.py` | Joins saved offer memory with revealed lot values to examine observed buyer price ceilings. |
| `scratch/orchestrator/live_digest.py` | Reads saved decision, LLM, lot, and configuration logs and prints a human-readable progress digest. |
| `scratch/orchestrator/oos_test.py` | Runs out-of-sample games through `sim.market_sim` using local tuning and different simulated conditions. |
| `scratch/orchestrator/replay/replay_markups.py` | Replays saved historical results through `Memory` and `strategy` to recalculate the markups the newer strategy would have requested. |
| `scratch/orchestrator/round_table.py` | Reads one saved competition memory file and tabulates per-round observations and price fields. |
| `scratch/orchestrator/run_after.py` | Watches the previous sandbox batch's decision log and launches `continuous.py` after its last game ends. |
| `scratch/orchestrator/seed_trace.py` | Runs selected simulator seeds with the paired-build settings and prints detailed strategy and round traces. |
| `scratch/orchestrator/sim_batch.py` | Runs a match-like batch with the tuned build through `sim.market_sim` and summarizes performance and decision behavior. |
| `scratch/orchestrator/switch_test.py` | Uses the simulator to compare continuing the current strategy with switching builds during a game. |
| `scratch/orchestrator/test_day20.py` | Creates a synthetic Day 20 round sequence and exercises `strategy.decide()` with `Memory`, practice, and festival states. |
| `scratch/orchestrator/test_spec08.py` | Uses `unittest` fixtures for festival protection and practice price behavior across `strategy`, `practice`, and `Memory`. |
| `scratch/orchestrator/test_spec10.py` | Uses published example rules and synthetic offer outcomes to check spec bounds, valuation, and candidate behavior in `appraisal`, `practice`, and `strategy`. |
| `scratch/orchestrator/test_spec11.py` | Exercises `main.py` configuration and LLM usage logging using controlled environment values and temporary files. |
| `scratch/orchestrator/test_spec12.py` | Exercises lot and placement log handling in `main.py`, using fake market responses for leaderboard and reveal. |
| `scratch/orchestrator/test_watcher.py` | Replays archived logs and supplies synthetic events to `tools/watch_match.py` to check fault reporting. |
| `scratch/orchestrator/timing_dry.py` | Measures local strategy, startup, and memory handling in a dry rehearsal with the simulator and the main and fallback source files. |
| `scratch/orchestrator/lot-timeline/build_timeline.py` | Combines local transcript-derived lots, API decisions, memory, and reveal data into `games.json`. |
| `scratch/orchestrator/lot-timeline/extract_transcript.py` | Extracts lot measurements and server clocks from saved Antigravity transcripts and writes `transcript_lots.json`. |
| `scratch/orchestrator/lot-timeline/match_deals.py` | Compares lot signatures across games to identify repeated deals and writes `games_dealt.json`. |
| `scratch/orchestrator/lot-timeline/summarize.py` | Reads the matched-deal dataset and renders Markdown tables by era and game. |
| `scratch/orchestrator/rigor/analyze.py` | Reads deduplicated games and valuation rules, estimates confidence intervals and stability, and writes `findings.md`. |
| `scratch/orchestrator/rigor/limit_models.py` | Compares which price normalizations best distinguish sold and above-limit offers using archived observations and the appraisal formula. |
| `scratch/orchestrator/rigor/sub/load.py` | Shared loader for archive JSON and JSONL and helpers for lot signatures and real-round selection. |
| `scratch/orchestrator/rigor/sub/t2.py` | Uses the representative deals selected by `t12.py` to print buyer-type demand grouped by round. |
| `scratch/orchestrator/rigor/sub/t3.py` | Uses `t12.py` deal selection to compare per-type totals and sequences over several rounds. |
| `scratch/orchestrator/rigor/sub/t4.py` | Checks whether distinct deals with equal stock share identical RFQ multisets by round. |
| `scratch/orchestrator/rigor/sub/t5.py` | Evaluates competing rounding rules for allocating total demand into bag quantities by buyer type. |
| `scratch/orchestrator/rigor/sub/t6.py` | Checks RFQ bag multiples, counts, and demand shares by buyer with the archived representative deals. |
| `scratch/orchestrator/rigor/sub/t7.py` | Studies how total demand per buyer type splits among individual RFQs. |
| `scratch/orchestrator/rigor/sub/t8.py` | Compares offer signatures across repeated deals and writes determinism evidence to `determinism.json`. |
| `scratch/orchestrator/rigor/sub/t9.py` | Compares repeat-deal bot behavior and unchanged RFQs by round. Writes determinism statistics and per-round JSON. |
| `scratch/orchestrator/rigor/sub/t10.py` | Tests a candidate round-capacity formula against recorded offers, competition memory, and notes. |
| `scratch/orchestrator/rigor/sub/t11.py` | Estimates buyer price limit brackets from outcomes in recorded deals and saves `limits.json`. |
| `scratch/orchestrator/rigor/sub/t12.py` | Selects representative deals and compares observed buyer demand with the proposed demand formula. Several neighboring scripts reuse its setup code. |
| `scratch/orchestrator/rigor/sub/t13.py` | Estimates lot eligibility and sample measurement noise from matched and revealed lots. Writes `power.json`. |
| `scratch/orchestrator/rigor/sub/t14.py` | Uses the `t12.py` deal set to check game-wide demand totals and stability of per-type coefficients in eight-round games. |

## Scratch build copies and snapshots

The `e2e/` files run together when the rehearsal launcher selects that copy. `oldbuild/` holds earlier modules used for comparisons. The `before` files preserve source from specific points in development. Their capabilities follow the copied code, so a saved entry point can still contain live API calls when executed.

| File | What it uses and interacts with |
| --- | --- |
| `scratch/orchestrator/e2e/appraisal.py` | Rehearsal copy of the valuation formula and appraisal payload builder. |
| `scratch/orchestrator/e2e/llm.py` | Rehearsal copy of the OpenAI-compatible gateway adapter. |
| `scratch/orchestrator/e2e/main.py` | Rehearsal copy of the live phase runner. Calls its sibling modules and writes local rehearsal logs. |
| `scratch/orchestrator/e2e/market.py` | Rehearsal copy of the `httpx` market client, instrumented by `e2e_launch.py` when run through that launcher. |
| `scratch/orchestrator/e2e/memory.py` | Rehearsal copy of the JSON store associating proposals with cleared results. |
| `scratch/orchestrator/e2e/practice.py` | Rehearsal copy of the practice round planner, using sibling strategy functions and memory. |
| `scratch/orchestrator/e2e/strategy.py` | Rehearsal copy of the round decision tree with spec bounds, revaluation, candidate ranking, and optional LLM planning. |
| `scratch/orchestrator/oldbuild/appraisal.py` | Earlier code for computing TV estimates from published rules and sample measurements. |
| `scratch/orchestrator/oldbuild/llm.py` | Earlier gateway adapter for structured trade plans. |
| `scratch/orchestrator/oldbuild/memory.py` | Earlier local store for round history, proposals, and clears. |
| `scratch/orchestrator/oldbuild/practice.py` | Earlier practice planner with spec-closeness scoring and prior-test checks. |
| `scratch/orchestrator/oldbuild/strategy.py` | Earlier rules and LLM decision logic, including the old practice and borderline-spec helpers. |
| `scratch/orchestrator/appraisal.before-spec06.py` | Appraisal snapshot containing the published formula and sample-based estimates before the later valuation changes. |
| `scratch/orchestrator/main.before-spec09.py` | Phase-loop snapshot with market calls, memory, the decision log, and optional sandbox advance. |
| `scratch/orchestrator/main.before-spec11.py` | Phase-loop snapshot that also captures leaderboard placement and sandbox reveal. |
| `scratch/orchestrator/main.before-spec12.py` | Phase-loop snapshot that already includes LLM usage and run configuration logging. |
| `scratch/orchestrator/market_sim.before-robustness.py` | Earlier offline simulation engine that imports appraisal, memory, and strategy for simulated decisions. |
| `scratch/orchestrator/practice.before-spec08.py` | Snapshot of the early practice planner using strategy spec checks. |
| `scratch/orchestrator/practice.before-spec08b.py` | Snapshot of that practice planner before the later practice round split. |
| `scratch/orchestrator/practice.before-spec10.py` | Practice price-limit and clearing-range planner before the newer edge valuation logic. |
| `scratch/orchestrator/practice.before-spec13.py` | Practice planning snapshot using prior observations before the later switch changes. |
| `scratch/orchestrator/strategy.before-spec02.py` | Early strategy snapshot with lot/spec checks, sell budgets, and optional LLM plans. |
| `scratch/orchestrator/strategy.before-spec03.py` | Strategy snapshot with failed-spec comparison and phase-aware pacing helpers. |
| `scratch/orchestrator/strategy.before-spec04.py` | Strategy snapshot with calendar range parsing for round-aware decisions. |
| `scratch/orchestrator/strategy.before-spec05.py` | Strategy snapshot of lot/spec decisions before subsequent buyer-specific pricing changes. |
| `scratch/orchestrator/strategy.before-spec08.py` | Strategy snapshot with spec margins and a separate practice planner call. |
| `scratch/orchestrator/strategy.before-spec08b.py` | Strategy snapshot immediately before the later practice-round split. |
| `scratch/orchestrator/strategy.before-spec10.py` | Strategy snapshot before the new edge revaluation logic, using the earlier spec-probe checks. |
| `scratch/orchestrator/strategy.before-spec13.py` | Strategy snapshot with appraisal and practice interactions, proven spec bounds, and revaluation before switch changes. |
