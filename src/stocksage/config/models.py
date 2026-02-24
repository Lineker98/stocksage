"""Pydantic models for StockSage configuration and data."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Input models ──


class StockEntry(BaseModel):
    """A single stock entry from the portfolio config JSON."""

    ticker: str
    name: str
    sector: str = ""
    cvm_code: int | None = None
    sec_cik: str | None = None
    extra_sources: list[str] = Field(default_factory=list)
    notes: str = ""


class AnalysisSettings(BaseModel):
    """Settings controlling the analysis pipeline."""

    quarters_lookback: int = 8
    include_macro: bool = True
    macro_focus_regions: list[str] = Field(default_factory=lambda: ["US", "BR"])
    language: str = "en"
    report_format: str = "markdown"


class PortfolioConfig(BaseModel):
    """Root model for input JSON validation."""

    portfolio: list[StockEntry]
    analysis_settings: AnalysisSettings = Field(default_factory=AnalysisSettings)


# ── Internal data models ──


class Market(str, Enum):
    BR = "BR"
    US = "US"


class StockInput(BaseModel):
    """Resolved stock input for the pipeline."""

    ticker: str
    market: Market
    cvm_code: int | None = None
    sec_cik: str | None = None
    name: str = ""
    sector: str = ""
    notes: str = ""

    @classmethod
    def from_entry(cls, entry: StockEntry) -> StockInput:
        if entry.cvm_code is not None:
            market = Market.BR
        elif entry.sec_cik is not None:
            market = Market.US
        elif entry.ticker.endswith(("3", "4", "5", "6", "11")) and len(entry.ticker) <= 6:
            market = Market.BR
        else:
            market = Market.US
        return cls(
            ticker=entry.ticker,
            market=market,
            cvm_code=entry.cvm_code,
            sec_cik=entry.sec_cik,
            name=entry.name,
            sector=entry.sector,
            notes=entry.notes,
        )


class FinancialStatement(BaseModel):
    """A single financial statement line item."""

    account_code: str
    account_name: str
    value: float
    currency: str = "BRL"
    period_end: date
    period_type: str = "annual"  # "annual" or "quarterly"
    statement_type: str = "income_statement"  # balance_sheet, income_statement, cash_flow


class FinancialData(BaseModel):
    """All financial data for a stock."""

    ticker: str
    market: Market
    company_name: str = ""
    sector: str = ""
    industry: str = ""
    currency: str = "BRL"
    statements: list[FinancialStatement] = Field(default_factory=list)
    price_history: list[dict[str, Any]] = Field(default_factory=list)
    current_price: float | None = None
    shares_outstanding: float | None = None
    market_cap: float | None = None
    dividend_history: list[dict[str, Any]] = Field(default_factory=list)
    extra_info: dict[str, Any] = Field(default_factory=dict)


class MacroData(BaseModel):
    """Macroeconomic data."""

    fed_funds_rate: float | None = None
    selic_rate: float | None = None
    cpi_yoy: float | None = None
    ipca_yoy: float | None = None
    gdp_growth: float | None = None
    unemployment_rate: float | None = None
    risk_free_rate: float | None = None
    equity_risk_premium: float = 0.055


# ── Output models ──


class AnalysisResult(BaseModel):
    """Results from all analysis modules."""

    ticker: str
    company_name: str = ""
    fundamental: dict[str, Any] = Field(default_factory=dict)
    quarterly_trends: dict[str, Any] = Field(default_factory=dict)
    sector_comparison: dict[str, Any] = Field(default_factory=dict)
    macro_impact: dict[str, Any] = Field(default_factory=dict)
    risks: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)


class ValuationMethod(str, Enum):
    DCF = "DCF"
    DDM = "DDM"
    MULTIPLES = "MULTIPLES"
    GRAHAM = "GRAHAM"
    CUSTOM = "CUSTOM"


class ValuationAssumptions(BaseModel):
    """Assumptions used in a valuation method."""

    method: ValuationMethod
    discount_rate: float = 0.10
    growth_rate: float = 0.05
    terminal_growth_rate: float = 0.03
    projection_years: int = 5
    margin_of_safety: float = 0.25
    custom_params: dict[str, Any] = Field(default_factory=dict)


class ValuationResult(BaseModel):
    """Result of a single valuation method."""

    method: ValuationMethod
    intrinsic_value: float
    current_price: float
    upside_pct: float
    margin_of_safety_price: float
    assumptions: ValuationAssumptions
    details: dict[str, Any] = Field(default_factory=dict)


class StockReport(BaseModel):
    """Complete report for a single stock."""

    ticker: str
    market: Market
    company_name: str = ""
    generated_at: datetime = Field(default_factory=datetime.now)
    financial_data: FinancialData | None = None
    analysis: AnalysisResult | None = None
    valuations: list[ValuationResult] = Field(default_factory=list)
    ai_narrative: str = ""
    recommendation: str = ""
