"""Markdown report generator."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from loguru import logger

from stocksage.config.models import (
    AnalysisResult,
    FinancialData,
    MacroData,
    StockReport,
    ValuationResult,
)


def _fmt(val: Any, fmt: str = ".2f") -> str:
    """Format a value, handling None."""
    if val is None:
        return "N/A"
    try:
        if fmt.endswith("%"):
            return f"{val:{fmt}}"
        return f"{val:{fmt}}"
    except (ValueError, TypeError):
        return str(val)


def _pct(val: Any) -> str:
    if val is None:
        return "N/A"
    return f"{val:.1%}"


def _num(val: Any) -> str:
    if val is None:
        return "N/A"
    if abs(val) >= 1e9:
        return f"{val/1e9:.2f}B"
    if abs(val) >= 1e6:
        return f"{val/1e6:.2f}M"
    if abs(val) >= 1e3:
        return f"{val/1e3:.1f}K"
    return f"{val:.2f}"


def generate_stock_report(report: StockReport, macro: MacroData | None = None) -> str:
    """Generate a full Markdown report for a single stock."""
    data = report.financial_data
    analysis = report.analysis
    valuations = report.valuations
    sections = []

    # Header
    sections.append(f"# {report.company_name} ({report.ticker}) - Investment Report")
    sections.append(f"\n*Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M')} | "
                    f"Market: {report.market.value}*\n")

    # Executive Summary (AI Narrative)
    sections.append("## Executive Summary\n")
    if report.ai_narrative:
        sections.append(report.ai_narrative)
    else:
        sections.append("*AI narrative not available.*")

    # Recommendation
    if report.recommendation:
        sections.append(f"\n### Recommendation: **{report.recommendation}**\n")

    # Company Overview
    if data:
        sections.append("## Company Overview\n")
        sections.append(f"| Metric | Value |")
        sections.append(f"|--------|-------|")
        sections.append(f"| **Ticker** | {data.ticker} |")
        sections.append(f"| **Sector** | {data.sector} |")
        sections.append(f"| **Industry** | {data.industry} |")
        sections.append(f"| **Currency** | {data.currency} |")
        sections.append(f"| **Current Price** | {_fmt(data.current_price)} |")
        sections.append(f"| **Market Cap** | {_num(data.market_cap)} |")
        sections.append(f"| **Shares Outstanding** | {_num(data.shares_outstanding)} |")
        sections.append("")

    # Financial Performance
    if analysis:
        fund = analysis.fundamental
        sections.append("## Financial Performance\n")
        sections.append("### Profitability\n")
        sections.append("| Metric | Value |")
        sections.append("|--------|-------|")
        sections.append(f"| Gross Margin | {_pct(fund.get('gross_margin'))} |")
        sections.append(f"| Operating Margin | {_pct(fund.get('operating_margin'))} |")
        sections.append(f"| Net Margin | {_pct(fund.get('net_margin'))} |")
        sections.append(f"| ROE | {_pct(fund.get('roe'))} |")
        sections.append(f"| ROA | {_pct(fund.get('roa'))} |")
        sections.append(f"| ROIC | {_pct(fund.get('roic'))} |")
        sections.append("")

        sections.append("### Leverage & Liquidity\n")
        sections.append("| Metric | Value |")
        sections.append("|--------|-------|")
        sections.append(f"| Debt/Equity | {_fmt(fund.get('debt_to_equity'))} |")
        sections.append(f"| Net Debt/EBITDA | {_fmt(fund.get('net_debt_to_ebitda'))} |")
        sections.append(f"| Current Ratio | {_fmt(fund.get('current_ratio'))} |")
        sections.append("")

        sections.append("### Cash Flow\n")
        sections.append("| Metric | Value |")
        sections.append("|--------|-------|")
        sections.append(f"| Operating CF | {_num(fund.get('operating_cf'))} |")
        sections.append(f"| Free Cash Flow | {_num(fund.get('fcf'))} |")
        sections.append(f"| FCF/Revenue | {_pct(fund.get('fcf_to_revenue'))} |")
        sections.append("")

        sections.append("### Per-Share Metrics\n")
        sections.append("| Metric | Value |")
        sections.append("|--------|-------|")
        sections.append(f"| EPS | {_fmt(fund.get('eps'))} |")
        sections.append(f"| Book Value/Share | {_fmt(fund.get('bvps'))} |")
        sections.append(f"| Dividends/Share | {_fmt(fund.get('dps'))} |")
        sections.append("")

        sections.append("### Growth\n")
        sections.append("| Metric | Value |")
        sections.append("|--------|-------|")
        sections.append(f"| Revenue CAGR | {_pct(fund.get('revenue_cagr'))} |")
        sections.append(f"| Earnings CAGR | {_pct(fund.get('earnings_cagr'))} |")
        sections.append("")

    # Quarterly Deep-Dive
    if analysis and analysis.quarterly_trends.get("quarters"):
        qt = analysis.quarterly_trends
        sections.append("## Quarterly Deep-Dive\n")
        if qt.get("revenue_yoy") is not None:
            sections.append(f"- Revenue YoY: {_pct(qt.get('revenue_yoy'))}")
        if qt.get("earnings_yoy") is not None:
            sections.append(f"- Earnings YoY: {_pct(qt.get('earnings_yoy'))}")
        if qt.get("revenue_qoq") is not None:
            sections.append(f"- Revenue QoQ: {_pct(qt.get('revenue_qoq'))}")
        sections.append("")

        quarters = qt["quarters"][:4]
        if quarters:
            sections.append("| Quarter | Revenue | Net Income |")
            sections.append("|---------|---------|------------|")
            for q in quarters:
                sections.append(
                    f"| {q['period']} | {_num(q.get('revenue'))} | {_num(q.get('net_income'))} |"
                )
            sections.append("")

    # Sector & Competitive Landscape
    if analysis and analysis.sector_comparison.get("peers"):
        sc = analysis.sector_comparison
        sections.append("## Sector & Competitive Landscape\n")
        peers = sc["peers"]
        if peers:
            sections.append("| Company | P/E | EV/EBITDA | Profit Margin | ROE |")
            sections.append("|---------|-----|-----------|---------------|-----|")
            for p in peers:
                sections.append(
                    f"| {p.get('name', p.get('ticker', 'N/A'))} | "
                    f"{_fmt(p.get('pe_ratio'))} | "
                    f"{_fmt(p.get('ev_ebitda'))} | "
                    f"{_pct(p.get('profit_margin'))} | "
                    f"{_pct(p.get('roe'))} |"
                )
            sections.append("")

    # Macro Context
    if analysis and analysis.macro_impact:
        mi = analysis.macro_impact
        sections.append("## Macroeconomic Context\n")
        sections.append("| Factor | Assessment |")
        sections.append("|--------|-----------|")
        if mi.get("interest_rate_sensitivity"):
            sections.append(f"| Interest Rate Sensitivity | {mi['interest_rate_sensitivity']} |")
        if mi.get("inflation_exposure"):
            sections.append(f"| Inflation Exposure | {mi['inflation_exposure']} |")
        if mi.get("economic_cycle"):
            sections.append(f"| Economic Cycle | {mi['economic_cycle']} |")
        if mi.get("currency_exposure"):
            sections.append(f"| Currency | {mi['currency_exposure']} |")
        sections.append("")

        if mi.get("interest_rate_note"):
            sections.append(f"- {mi['interest_rate_note']}")
        if mi.get("inflation_note"):
            sections.append(f"- {mi['inflation_note']}")
        if mi.get("currency_note"):
            sections.append(f"- {mi['currency_note']}")
        sections.append("")

    # Risk Assessment
    if analysis:
        sections.append("## Risk Assessment\n")
        if analysis.risks:
            sections.append("### Risks\n")
            for r in analysis.risks:
                sections.append(f"- {r}")
            sections.append("")
        if analysis.strengths:
            sections.append("### Strengths\n")
            for s in analysis.strengths:
                sections.append(f"- {s}")
            sections.append("")

    # Valuation & Target Price
    if valuations:
        sections.append("## Valuation & Target Price\n")
        sections.append("| Method | Intrinsic Value | Current Price | Upside | MoS Price |")
        sections.append("|--------|----------------|---------------|--------|-----------|")
        for v in valuations:
            sections.append(
                f"| {v.method.value} | {v.intrinsic_value:.2f} | "
                f"{v.current_price:.2f} | {v.upside_pct:+.1%} | "
                f"{v.margin_of_safety_price:.2f} |"
            )

        if len(valuations) > 1:
            avg = sum(v.intrinsic_value for v in valuations) / len(valuations)
            avg_up = sum(v.upside_pct for v in valuations) / len(valuations)
            sections.append(
                f"| **Blended Average** | **{avg:.2f}** | "
                f"{valuations[0].current_price:.2f} | **{avg_up:+.1%}** | - |"
            )
        sections.append("")

        # Sensitivity table for DCF
        dcf_result = next((v for v in valuations if v.method.value == "DCF"), None)
        if dcf_result:
            sections.append("### DCF Sensitivity (Intrinsic Value)\n")
            base_growth = dcf_result.assumptions.growth_rate
            base_discount = dcf_result.assumptions.discount_rate
            growths = [base_growth - 0.02, base_growth - 0.01, base_growth, base_growth + 0.01, base_growth + 0.02]
            discounts = [base_discount - 0.01, base_discount, base_discount + 0.01]

            header = "| Growth \\ Discount |"
            for d in discounts:
                header += f" {d:.1%} |"
            sections.append(header)
            sections.append("|" + "---|" * (len(discounts) + 1))

            for g in growths:
                row = f"| {g:.1%} |"
                for d in discounts:
                    # Simplified recalculation
                    base_details = dcf_result.details
                    base_fcf = base_details.get("base_fcf", 0)
                    years = dcf_result.assumptions.projection_years
                    shares = (data.shares_outstanding or 1) if data else 1

                    if d > g and base_fcf and shares:
                        pv_sum = 0
                        cf = base_fcf
                        for yr in range(1, years + 1):
                            cf *= (1 + g)
                            pv_sum += cf / (1 + d) ** yr
                        tv = cf * (1 + min(g, 0.03)) / (d - min(g, 0.03))
                        pv_tv = tv / (1 + d) ** years
                        ev = pv_sum + pv_tv
                        debt = base_details.get("net_debt", 0)
                        val = (ev - debt) / shares
                        row += f" {val:.2f} |"
                    else:
                        row += " N/A |"
                sections.append(row)
            sections.append("")

    # Bull vs Bear Case
    if analysis:
        sections.append("## Bull vs Bear Case\n")
        sections.append("### Bull Case\n")
        for s in (analysis.strengths or ["No specific bullish factors identified"]):
            sections.append(f"- {s}")
        sections.append("")
        sections.append("### Bear Case\n")
        for r in (analysis.risks or ["No specific bearish factors identified"]):
            sections.append(f"- {r}")
        sections.append("")

    # Appendix
    sections.append("## Appendix\n")
    sections.append("### Data Sources\n")
    if data:
        if data.market.value == "BR":
            sections.append("- Financial Statements: CVM (Comissao de Valores Mobiliarios)")
        else:
            sections.append("- Financial Statements: SEC EDGAR")
        sections.append("- Market Data: Yahoo Finance")
        sections.append("- Macroeconomic Data: FRED (Federal Reserve Economic Data)")
    sections.append("")

    # Disclaimer
    sections.append("---\n")
    sections.append("*Disclaimer: This report is generated automatically for educational and "
                    "informational purposes only. It does not constitute investment advice. "
                    "Always conduct your own research and consult with a qualified financial "
                    "advisor before making investment decisions.*\n")

    return "\n".join(sections)


def save_report(report: StockReport, macro: MacroData | None = None) -> Path:
    """Save report to file and return the path."""
    content = generate_stock_report(report, macro)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    filepath = reports_dir / f"{report.ticker}_{timestamp}.md"
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"Report saved to {filepath}")
    return filepath


def generate_portfolio_summary(reports: list[StockReport]) -> str:
    """Generate a portfolio comparison summary."""
    sections = []
    sections.append("# Portfolio Summary\n")
    sections.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n")

    sections.append("| Ticker | Company | Market | Price | Recommendation | Avg Upside |")
    sections.append("|--------|---------|--------|-------|---------------|------------|")

    for r in reports:
        avg_upside = ""
        if r.valuations:
            avg = sum(v.upside_pct for v in r.valuations) / len(r.valuations)
            avg_upside = f"{avg:+.1%}"
        price = f"{r.financial_data.current_price:.2f}" if r.financial_data and r.financial_data.current_price else "N/A"
        sections.append(
            f"| {r.ticker} | {r.company_name} | {r.market.value} | "
            f"{price} | {r.recommendation} | {avg_upside} |"
        )

    sections.append("")
    return "\n".join(sections)
