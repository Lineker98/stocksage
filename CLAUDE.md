# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run all tests
uv run pytest -x -v

# Run a single test file
uv run pytest tests/test_valuation/test_dcf.py -v

# Run a single test
uv run pytest tests/test_valuation/test_dcf.py::test_dcf_basic -v

# Run the CLI
uv run stocksage --help
uv run stocksage analyze -c config/example_portfolio.json --ticker PETR4 --skip-ai --auto
uv run stocksage analyze -c config/example_portfolio.json --ticker PRIO3.SA --skip-ai --auto
uv run stocksage cache --clear
uv run stocksage info

# Install package in editable mode (required after first clone or pyproject.toml changes)
uv pip install -e .
```

## Architecture

The pipeline for `stocksage analyze` flows through five stages in sequence:

```
PortfolioConfig (JSON) → StockInput → FinancialData → AnalysisResult → ValuationResult[] → StockReport → .md file
```

### 1. Config layer (`src/stocksage/config/`)

- `models.py` is the single source of truth for all Pydantic v2 models. Input → internal → output models are all here.
- `StockInput.from_entry()` resolves market (BR/US) from `cvm_code`, `sec_cik`, or ticker suffix heuristic. **Tickers are stored as-is from the config** (e.g., `PRIO3.SA` stays `PRIO3.SA`).
- `settings.py` uses `pydantic-settings` with `lru_cache`. All env vars are loaded once; call `get_settings()` everywhere.

### 2. Data layer (`src/stocksage/data/`)

- `fetcher.py` is the entry point. It runs all fetches concurrently with `asyncio.gather()` and returns a `FinancialData` object.
- `cvm_api.py` downloads CVM ZIP files and parses CSV statements. **CVM `VL_CONTA` values are in R$ thousands (mil reais) — multiplied by 1000 at parse time** to store actual BRL.
- `sec_edgar.py` reads SEC XBRL company facts JSON. Values are in USD (already in full units, no scaling needed).
- `market_data.py` wraps yfinance. All calls use `asyncio.to_thread()` since yfinance is synchronous. **BR tickers get `.SA` appended only if not already present** (`_get_yf_ticker` checks `endswith(".SA")`).
- `macro.py` wraps fredapi. Returns empty `MacroData` gracefully if no `FRED_API_KEY`.
- All async fetch functions are decorated with `@cached(ttl=...)` from `utils/cache.py`.

### 3. Analysis layer (`src/stocksage/analysis/`)

Each module is a pure function `analyze_*(data, ...) -> dict`. They read `FinancialStatement` records by matching `account_code` against `ACCOUNT_MAP` (defined in `fundamental.py`). The account codes are CVM/XBRL codes that both BR and US parsers normalize to (e.g., `3.01` = Revenue, `3.11` = Net Income).

- `sector.py` fetches live yfinance data for peers. **Must not append `.SA` if `data.ticker` already ends with `.SA`** — guard is `not data.ticker.endswith(".SA")`.

### 4. Valuation layer (`src/stocksage/valuation/`)

- `engine.py` has two entry points: `run_interactive_valuation()` (prompts user) and `run_auto_valuation()` (uses smart defaults, for `--auto` mode).
- Smart defaults in `_get_smart_defaults()` derive `discount_rate` from CAPM: `risk_free + beta * equity_risk_premium`. Growth rate is averaged from `revenue_cagr` and `earnings_cagr`, capped at 25%.
- Each method module (`dcf.py`, `ddm.py`, etc.) has a single `async def run(data, analysis, macro, assumptions) -> ValuationResult | None`. Returns `None` if prerequisites are missing (negative FCF, no dividends, etc.).
- DCF terminal value formula: `TV = FCF_last * (1 + terminal_g) / (discount - terminal_g)`. The sensitivity table in `report/generator.py` uses `terminal_g = min(g, terminal_growth_rate)` as the gate condition, NOT the full growth rate.

### 5. Report layer (`src/stocksage/report/generator.py`)

- `generate_stock_report(report, macro)` returns a Markdown string. `save_report()` writes to `reports/{TICKER}_{timestamp}.md`.
- The `_num()` helper formats large numbers with B/M/K suffixes based on magnitude. Since CVM values are stored in full BRL (after ×1000), a PETR4 revenue of ~R$600B displays as "600.00B".

### Cache

`utils/cache.py` wraps `diskcache.Cache` with a SHA-256 keyed `@cached(ttl)` decorator. Cache lives in `.cache/stocksage/` (configurable via `CACHE_DIR`). TTLs: market data = 2h, filings = 24h, macro = 12h. Running `stocksage cache --clear` or calling `clear_cache()` busts it entirely.

## Key data quirks

| Source | Unit | Notes |
|--------|------|-------|
| CVM DFP/ITR | R$ thousands → stored as R$ (×1000 at parse) | Annual + quarterly ZIPs per year |
| SEC XBRL | USD (full) | Filtered to 10-K and 10-Q forms only |
| yfinance | varies | BR tickers need `.SA` suffix; check before appending |
| FRED | % (raw) → stored as decimal (÷100) | Optional; returns empty MacroData if no key |

## Environment

Copy `.env.example` to `.env`. Only `ANTHROPIC_API_KEY` and `FRED_API_KEY` are optional — the tool runs without them (skips AI narrative and uses default macro values). `SEC_USER_AGENT` should be set to a real email for SEC compliance.
