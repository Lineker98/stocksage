# StockSage

A Python CLI that fetches financial data from public sources, runs fundamental and valuation analysis, optionally generates an AI-written investment narrative via Claude, and outputs a comprehensive Markdown report.

Supports **Brazilian stocks** (via CVM) and **US stocks** (via SEC EDGAR), with market data from Yahoo Finance and macroeconomic context from FRED.

---

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 0.10+

Optional for full functionality:
- Anthropic API key — AI narrative generation
- FRED API key — macroeconomic data (interest rates, CPI, GDP)

---

## Installation

```bash
git clone <repo>
cd stock-analysis

# Install dependencies and the package
uv sync
uv pip install -e .

# Copy and fill in environment variables
cp .env.example .env
```

---

## Configuration

### Environment variables (`.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | No | Enables AI narrative generation (Claude) |
| `FRED_API_KEY` | No | Enables macroeconomic data from FRED |
| `SEC_USER_AGENT` | Recommended | Identifies your requests to SEC EDGAR (use a real email) |
| `CACHE_DIR` | No | Cache directory (default: `.cache/stocksage`) |
| `LOG_LEVEL` | No | Logging level (default: `INFO`) |
| `CLAUDE_MODEL` | No | Claude model to use (default: `claude-sonnet-4-20250514`) |

### Portfolio config (JSON)

Pass a JSON file to `--config`. See `config/example_portfolio.json` for a full example.

```json
{
  "portfolio": [
    {
      "ticker": "PETR4",
      "name": "Petrobras",
      "sector": "Energy",
      "cvm_code": 9512
    },
    {
      "ticker": "AAPL",
      "name": "Apple Inc.",
      "sector": "Technology",
      "sec_cik": "0000320193"
    }
  ],
  "analysis_settings": {
    "quarters_lookback": 8,
    "include_macro": true,
    "language": "en"
  }
}
```

**Stock fields:**

| Field | Type | Purpose |
|-------|------|---------|
| `ticker` | string | Trading symbol. Use the plain ticker (`PETR4`, `AAPL`) — do not append `.SA`. |
| `name` | string | Company name |
| `sector` | string | Enables sector peer comparison |
| `cvm_code` | integer | Brazilian stocks — used to fetch CVM filings. Find it on the [CVM portal](https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx). |
| `sec_cik` | string | US stocks — used to fetch SEC EDGAR filings. Find it on [SEC EDGAR](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany). |

Market is auto-detected: `cvm_code` → BR, `sec_cik` → US, ticker suffix (`3`, `4`, `5`, `6`, `11` ≤ 6 chars) → BR, otherwise → US.

---

## Usage

### Analyze stocks

```bash
# Interactive mode — prompts for valuation assumptions, optionally generates AI narrative
uv run stocksage analyze -c config/example_portfolio.json --ticker PETR4

# Auto mode — uses smart defaults, no prompts, skips AI
uv run stocksage analyze -c config/example_portfolio.json --ticker AAPL --auto --skip-ai

# Full portfolio, all features
uv run stocksage analyze -c config/example_portfolio.json

# More historical data
uv run stocksage analyze -c config/example_portfolio.json --ticker VALE3 --years 10 --auto --skip-ai
```

**Options:**

| Flag | Description |
|------|-------------|
| `-c`, `--config` | Path to portfolio JSON (required) |
| `-t`, `--ticker` | Analyze only this ticker from the config |
| `--auto` | Non-interactive: use smart default valuation assumptions |
| `--skip-ai` | Skip Claude API narrative generation |
| `--skip-valuation` | Skip all valuation methods |
| `-y`, `--years` | Years of historical data to fetch (default: 5) |

### Other commands

```bash
# Show raw fetched data without running analysis
uv run stocksage fetch -c config/example_portfolio.json

# Clear the disk cache
uv run stocksage cache --clear

# Show current configuration
uv run stocksage info
```

---

## Output

Reports are saved to `reports/{TICKER}_{timestamp}.md`. Each report contains:

- **Executive Summary** — AI-generated narrative (if enabled)
- **Recommendation** — BUY / HOLD / SELL based on average valuation upside (>15% = BUY, <−10% = SELL)
- **Company Overview** — price, market cap, sector
- **Financial Performance** — profitability, leverage, liquidity, cash flow, per-share metrics, CAGR
- **Quarterly Deep-Dive** — YoY and QoQ trends, last 4 quarters table
- **Sector & Competitive Landscape** — peer comparison table
- **Macroeconomic Context** — interest rate sensitivity, inflation exposure, currency
- **Risk Assessment** — identified risks and strengths
- **Valuation & Target Price** — table of all methods + DCF sensitivity matrix
- **Bull vs Bear Case**

When analyzing multiple stocks, a `reports/PORTFOLIO_SUMMARY.md` comparison table is also generated.

---

## Valuation methods

| Method | Prerequisites |
|--------|--------------|
| **DCF** | Positive free cash flow + shares outstanding |
| **DDM** | Dividend history |
| **Multiples** | Positive EPS or book value (peer median P/E, EV/EBITDA, P/B) |
| **Graham** | Positive EPS; adds Graham Number if BVPS also available |
| **Custom** | Any — user provides a Python expression with variables like `fcf`, `eps`, `bvps`, `revenue`, `shares` |

In `--auto` mode, discount rates are derived from CAPM (`risk_free + beta × ERP`) and growth rates from historical CAGR, capped at 25%.

---

## Data sources

| Data | Source | Cache TTL |
|------|--------|-----------|
| BR financial statements | [CVM open data](https://dados.cvm.gov.br/) (DFP annual + ITR quarterly) | 24h |
| US financial statements | [SEC EDGAR XBRL](https://data.sec.gov/) (10-K + 10-Q) | 24h |
| Market prices, info, dividends | Yahoo Finance (via yfinance) | 2h |
| Macro (rates, CPI, GDP) | [FRED](https://fred.stlouisfed.org/) | 12h |

All network calls are cached to disk at `.cache/stocksage/`. Run `stocksage cache --clear` to force fresh data.

---

## Development

```bash
# Run tests
uv run pytest -x -v

# Run a single test
uv run pytest tests/test_valuation/test_dcf.py::test_dcf_basic -v
```

---

## Disclaimer

StockSage is for educational and informational purposes only. It does not constitute investment advice. Always conduct your own research and consult a qualified financial advisor before making investment decisions.
