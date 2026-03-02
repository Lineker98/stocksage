"""Tests for report generator."""

from __future__ import annotations

import pytest

from stocksage.config.models import (
    MacroData,
    Market,
    StockReport,
    ValuationAssumptions,
    ValuationMethod,
    ValuationResult,
)
from stocksage.report.generator import generate_stock_report, generate_portfolio_summary


@pytest.fixture
def sample_valuation():
    return ValuationResult(
        method=ValuationMethod.DCF,
        intrinsic_value=45.00,
        current_price=35.50,
        upside_pct=0.2676,
        margin_of_safety_price=33.75,
        assumptions=ValuationAssumptions(method=ValuationMethod.DCF),
        details={"base_fcf": 20_000_000},
    )


@pytest.fixture
def sample_report(sample_financial_data, sample_analysis, sample_valuation):
    return StockReport(
        ticker="PETR4",
        market=Market.BR,
        company_name="Petrobras",
        financial_data=sample_financial_data,
        analysis=sample_analysis,
        valuations=[sample_valuation],
        ai_narrative="This is a test AI narrative.",
        recommendation="BUY",
    )


class TestGenerateStockReport:
    def test_report_has_header(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "# Petrobras (PETR4)" in md
        assert "Investment Report" in md

    def test_report_has_executive_summary(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "## Executive Summary" in md
        assert "test AI narrative" in md

    def test_report_has_recommendation(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "**BUY**" in md

    def test_report_has_company_overview(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "## Company Overview" in md
        assert "PETR4" in md
        assert "Energy" in md

    def test_report_has_financial_performance(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "## Financial Performance" in md
        assert "Profitability" in md
        assert "Leverage" in md

    def test_report_has_valuation(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "## Valuation & Target Price" in md
        assert "DCF" in md
        assert "45.00" in md

    def test_report_has_risk_assessment(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "## Risk Assessment" in md

    def test_report_has_disclaimer(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "Disclaimer" in md

    def test_report_has_data_sources(self, sample_report):
        md = generate_stock_report(sample_report)
        assert "CVM" in md  # BR stock should mention CVM

    def test_report_without_ai(self, sample_report):
        sample_report.ai_narrative = ""
        md = generate_stock_report(sample_report)
        assert "AI narrative not available" in md


class TestPortfolioSummary:
    def test_summary_table(self, sample_report):
        md = generate_portfolio_summary([sample_report])
        assert "Portfolio Summary" in md
        assert "PETR4" in md
        assert "BUY" in md

    def test_multiple_reports(self, sample_report):
        report2 = sample_report.model_copy()
        report2.ticker = "VALE3"
        report2.company_name = "Vale"
        report2.recommendation = "HOLD"
        md = generate_portfolio_summary([sample_report, report2])
        assert "PETR4" in md
        assert "VALE3" in md
