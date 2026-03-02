"""Shared test fixtures."""

from __future__ import annotations

from datetime import date

import pytest

from stocksage.config.models import (
    AnalysisResult,
    AnalysisSettings,
    FinancialData,
    FinancialStatement,
    MacroData,
    Market,
    PortfolioConfig,
    StockEntry,
    StockInput,
    ValuationAssumptions,
    ValuationMethod,
)


@pytest.fixture
def sample_br_entry():
    return StockEntry(
        ticker="PETR4",
        name="Petrobras",
        sector="Energy",
        cvm_code=9512,
        notes="Brazilian oil company",
    )


@pytest.fixture
def sample_us_entry():
    return StockEntry(
        ticker="AAPL",
        name="Apple Inc.",
        sector="Technology",
        sec_cik="0000320193",
    )


@pytest.fixture
def sample_portfolio(sample_br_entry, sample_us_entry):
    return PortfolioConfig(
        portfolio=[sample_br_entry, sample_us_entry],
        analysis_settings=AnalysisSettings(),
    )


@pytest.fixture
def sample_statements():
    """Generate sample financial statements."""
    stmts = []
    for year in [2023, 2024]:
        period_end = date(year, 12, 31)
        stmts.extend([
            FinancialStatement(
                account_code="3.01", account_name="Revenue",
                value=100_000_000 * (1.1 if year == 2024 else 1),
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="income_statement",
            ),
            FinancialStatement(
                account_code="3.03", account_name="Gross Profit",
                value=40_000_000 * (1.1 if year == 2024 else 1),
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="income_statement",
            ),
            FinancialStatement(
                account_code="3.05", account_name="EBIT",
                value=25_000_000 * (1.1 if year == 2024 else 1),
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="income_statement",
            ),
            FinancialStatement(
                account_code="3.11", account_name="Net Income",
                value=15_000_000 * (1.1 if year == 2024 else 1),
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="income_statement",
            ),
            FinancialStatement(
                account_code="1", account_name="Total Assets",
                value=500_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="balance_sheet",
            ),
            FinancialStatement(
                account_code="1.01", account_name="Current Assets",
                value=150_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="balance_sheet",
            ),
            FinancialStatement(
                account_code="2.01", account_name="Current Liabilities",
                value=100_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="balance_sheet",
            ),
            FinancialStatement(
                account_code="2.03", account_name="Equity",
                value=200_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="balance_sheet",
            ),
            FinancialStatement(
                account_code="2.01.04", account_name="Long-term Debt",
                value=100_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="balance_sheet",
            ),
            FinancialStatement(
                account_code="6.01", account_name="Operating CF",
                value=30_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="cash_flow",
            ),
            FinancialStatement(
                account_code="6.02.01", account_name="CapEx",
                value=-10_000_000,
                currency="BRL", period_end=period_end,
                period_type="annual", statement_type="cash_flow",
            ),
        ])
    return stmts


@pytest.fixture
def sample_financial_data(sample_statements):
    return FinancialData(
        ticker="PETR4",
        market=Market.BR,
        company_name="Petrobras",
        sector="Energy",
        industry="Oil & Gas",
        currency="BRL",
        statements=sample_statements,
        current_price=35.50,
        shares_outstanding=1_000_000_000,
        market_cap=35_500_000_000,
        dividend_history=[
            {"date": "2024-06-15", "dividend": 1.50},
            {"date": "2024-03-15", "dividend": 1.20},
            {"date": "2023-12-15", "dividend": 1.00},
            {"date": "2023-09-15", "dividend": 0.80},
            {"date": "2023-06-15", "dividend": 0.90},
        ],
        extra_info={
            "beta": 1.2,
            "trailingPE": 5.5,
            "enterpriseToEbitda": 3.8,
            "profitMargins": 0.15,
            "returnOnEquity": 0.25,
            "bookValue": 15.0,
            "priceToBook": 2.3,
        },
    )


@pytest.fixture
def sample_macro():
    return MacroData(
        fed_funds_rate=0.05,
        selic_rate=0.1075,
        cpi_yoy=3.2,
        gdp_growth=2.1,
        unemployment_rate=3.8,
        risk_free_rate=0.045,
        equity_risk_premium=0.055,
    )


@pytest.fixture
def sample_analysis(sample_financial_data):
    return AnalysisResult(
        ticker="PETR4",
        company_name="Petrobras",
        fundamental={
            "gross_margin": 0.40,
            "operating_margin": 0.25,
            "net_margin": 0.15,
            "roe": 0.075,
            "roa": 0.03,
            "roic": 0.055,
            "debt_to_equity": 0.50,
            "current_ratio": 1.50,
            "fcf": 20_000_000,
            "fcf_to_revenue": 0.20,
            "operating_cf": 30_000_000,
            "eps": 0.0165,
            "bvps": 0.20,
            "dps": 2.70,
            "revenue": 100_000_000,
            "net_income": 15_000_000,
            "total_assets": 500_000_000,
            "equity": 200_000_000,
            "long_term_debt": 100_000_000,
            "shares_outstanding": 1_000_000_000,
            "revenue_cagr": 0.10,
            "earnings_cagr": 0.10,
        },
        quarterly_trends={"quarters": [], "revenue_yoy": 0.12},
        sector_comparison={"peers": []},
        macro_impact={},
        risks=["Elevated debt levels (D/E: 0.50)"],
        strengths=["Positive free cash flow", "Consistent dividend payment history"],
    )


@pytest.fixture
def dcf_assumptions():
    return ValuationAssumptions(
        method=ValuationMethod.DCF,
        discount_rate=0.10,
        growth_rate=0.05,
        terminal_growth_rate=0.03,
        projection_years=5,
        margin_of_safety=0.25,
    )


@pytest.fixture
def graham_assumptions():
    return ValuationAssumptions(
        method=ValuationMethod.GRAHAM,
        discount_rate=0.10,
        growth_rate=0.05,
        terminal_growth_rate=0.03,
        projection_years=5,
        margin_of_safety=0.25,
    )
