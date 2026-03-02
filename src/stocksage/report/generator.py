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


_LABELS: dict[str, dict[str, str]] = {
    "en": {
        # Report header
        "investment_report": "Investment Report",
        "generated": "Generated",
        "market": "Market",
        # Sections
        "executive_summary": "Executive Summary",
        "recommendation": "Recommendation",
        "company_overview": "Company Overview",
        "financial_performance": "Financial Performance",
        "quarterly_deep_dive": "Quarterly Deep-Dive",
        "sector_landscape": "Sector & Competitive Landscape",
        "macro_context": "Macroeconomic Context",
        "risk_assessment": "Risk Assessment",
        "valuation": "Valuation & Target Price",
        "bull_bear": "Bull vs Bear Case",
        "appendix": "Appendix",
        "data_sources": "Data Sources",
        "portfolio_summary": "Portfolio Summary",
        # Sub-sections
        "profitability": "Profitability",
        "leverage_liquidity": "Leverage & Liquidity",
        "cash_flow": "Cash Flow",
        "per_share": "Per-Share Metrics",
        "growth": "Growth",
        "risks": "Risks",
        "strengths": "Strengths",
        "bull_case": "Bull Case",
        "bear_case": "Bear Case",
        "dcf_sensitivity": "DCF Sensitivity (Intrinsic Value)",
        # Column headers
        "metric": "Metric",
        "value": "Value",
        "company": "Company",
        "factor": "Factor",
        "assessment": "Assessment",
        "method": "Method",
        "intrinsic_value": "Intrinsic Value",
        "current_price": "Current Price",
        "upside": "Upside",
        "mos_price": "MoS Price",
        "quarter": "Quarter",
        "revenue": "Revenue",
        "net_income": "Net Income",
        "blended_avg": "Blended Average",
        "ticker": "Ticker",
        "avg_upside": "Avg Upside",
        # Metric labels
        "gross_margin": "Gross Margin",
        "operating_margin": "Operating Margin",
        "net_margin": "Net Margin",
        "roe": "ROE",
        "roa": "ROA",
        "roic": "ROIC",
        "debt_equity": "Debt/Equity",
        "net_debt_ebitda": "Net Debt/EBITDA",
        "current_ratio": "Current Ratio",
        "operating_cf": "Operating CF",
        "free_cash_flow": "Free Cash Flow",
        "fcf_revenue": "FCF/Revenue",
        "eps": "EPS",
        "bvps": "Book Value/Share",
        "dps": "Dividends/Share",
        "revenue_cagr": "Revenue CAGR",
        "earnings_cagr": "Earnings CAGR",
        "sector": "Sector",
        "industry": "Industry",
        "market_cap": "Market Cap",
        "shares_outstanding": "Shares Outstanding",
        "currency": "Currency",
        "interest_rate_sensitivity": "Interest Rate Sensitivity",
        "inflation_exposure": "Inflation Exposure",
        "economic_cycle": "Economic Cycle",
        # Inline
        "ai_not_available": "*AI narrative not available.*",
        "revenue_yoy": "Revenue YoY",
        "earnings_yoy": "Earnings YoY",
        "revenue_qoq": "Revenue QoQ",
        "no_bullish": "No specific bullish factors identified",
        "no_bearish": "No specific bearish factors identified",
        "growth_discount": "Growth \\ Discount",
        "market_data_src": "Market Data: Yahoo Finance",
        "macro_data_src": "Macroeconomic Data: FRED (Federal Reserve Economic Data)",
        "disclaimer": (
            "*Disclaimer: This report is generated automatically for educational and "
            "informational purposes only. It does not constitute investment advice. "
            "Always conduct your own research and consult with a qualified financial "
            "advisor before making investment decisions.*"
        ),
    },
    "pt-br": {
        # Report header
        "investment_report": "Relatório de Investimento",
        "generated": "Gerado",
        "market": "Mercado",
        # Sections
        "executive_summary": "Resumo Executivo",
        "recommendation": "Recomendação",
        "company_overview": "Visão Geral da Empresa",
        "financial_performance": "Desempenho Financeiro",
        "quarterly_deep_dive": "Análise Trimestral",
        "sector_landscape": "Setor e Concorrência",
        "macro_context": "Contexto Macroeconômico",
        "risk_assessment": "Avaliação de Riscos",
        "valuation": "Valuation e Preço-Alvo",
        "bull_bear": "Cenário Otimista vs Pessimista",
        "appendix": "Apêndice",
        "data_sources": "Fontes de Dados",
        "portfolio_summary": "Resumo da Carteira",
        # Sub-sections
        "profitability": "Rentabilidade",
        "leverage_liquidity": "Alavancagem e Liquidez",
        "cash_flow": "Fluxo de Caixa",
        "per_share": "Métricas por Ação",
        "growth": "Crescimento",
        "risks": "Riscos",
        "strengths": "Pontos Fortes",
        "bull_case": "Cenário Otimista",
        "bear_case": "Cenário Pessimista",
        "dcf_sensitivity": "Sensibilidade do DCF (Valor Intrínseco)",
        # Column headers
        "metric": "Métrica",
        "value": "Valor",
        "company": "Empresa",
        "factor": "Fator",
        "assessment": "Avaliação",
        "method": "Método",
        "intrinsic_value": "Valor Intrínseco",
        "current_price": "Preço Atual",
        "upside": "Potencial",
        "mos_price": "Preço c/ Margem",
        "quarter": "Trimestre",
        "revenue": "Receita",
        "net_income": "Lucro Líquido",
        "blended_avg": "Média Ponderada",
        "ticker": "Ativo",
        "avg_upside": "Potencial Médio",
        # Metric labels
        "gross_margin": "Margem Bruta",
        "operating_margin": "Margem Operacional",
        "net_margin": "Margem Líquida",
        "roe": "ROE",
        "roa": "ROA",
        "roic": "ROIC",
        "debt_equity": "Dívida/PL",
        "net_debt_ebitda": "Dívida Líq./EBITDA",
        "current_ratio": "Liquidez Corrente",
        "operating_cf": "FC Operacional",
        "free_cash_flow": "Fluxo de Caixa Livre",
        "fcf_revenue": "FCL/Receita",
        "eps": "LPA",
        "bvps": "VPA",
        "dps": "DPA",
        "revenue_cagr": "CAGR de Receita",
        "earnings_cagr": "CAGR de Lucro",
        "sector": "Setor",
        "industry": "Indústria",
        "market_cap": "Valor de Mercado",
        "shares_outstanding": "Ações em Circulação",
        "currency": "Moeda",
        "interest_rate_sensitivity": "Sensib. a Juros",
        "inflation_exposure": "Exposição à Inflação",
        "economic_cycle": "Ciclo Econômico",
        # Inline
        "ai_not_available": "*Narrativa de IA não disponível.*",
        "revenue_yoy": "Receita A/A",
        "earnings_yoy": "Lucro A/A",
        "revenue_qoq": "Receita T/T",
        "no_bullish": "Nenhum fator otimista específico identificado",
        "no_bearish": "Nenhum fator pessimista específico identificado",
        "growth_discount": "Crescimento \\ Desconto",
        "market_data_src": "Dados de Mercado: Yahoo Finance",
        "macro_data_src": "Dados Macroeconômicos: FRED",
        "disclaimer": (
            "*Isenção de responsabilidade: Este relatório é gerado automaticamente para fins "
            "educacionais e informativos apenas. Não constitui aconselhamento de investimento. "
            "Sempre realize sua própria pesquisa e consulte um assessor financeiro qualificado "
            "antes de tomar decisões de investimento.*"
        ),
    },
}


def _get_labels(language: str) -> dict[str, str]:
    lang = language.lower()
    base = _LABELS["en"]
    override = _LABELS.get(lang, {})
    return {**base, **override}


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


def generate_stock_report(
    report: StockReport, macro: MacroData | None = None, language: str = "en"
) -> str:
    """Generate a full Markdown report for a single stock."""
    L = _get_labels(language)
    data = report.financial_data
    analysis = report.analysis
    valuations = report.valuations
    sections = []

    # Header
    sections.append(f"# {report.company_name} ({report.ticker}) - {L['investment_report']}")
    sections.append(
        f"\n*{L['generated']}: {report.generated_at.strftime('%Y-%m-%d %H:%M')} | "
        f"{L['market']}: {report.market.value}*\n"
    )

    # Executive Summary (AI Narrative)
    sections.append(f"## {L['executive_summary']}\n")
    if report.ai_narrative:
        sections.append(report.ai_narrative)
    else:
        sections.append(L["ai_not_available"])

    # Recommendation
    if report.recommendation:
        sections.append(f"\n### {L['recommendation']}: **{report.recommendation}**\n")

    # Company Overview
    if data:
        sections.append(f"## {L['company_overview']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append(f"|--------|-------|")
        sections.append(f"| **{L['ticker']}** | {data.ticker} |")
        sections.append(f"| **{L['sector']}** | {data.sector} |")
        sections.append(f"| **{L['industry']}** | {data.industry} |")
        sections.append(f"| **{L['currency']}** | {data.currency} |")
        sections.append(f"| **{L['current_price']}** | {_fmt(data.current_price)} |")
        sections.append(f"| **{L['market_cap']}** | {_num(data.market_cap)} |")
        sections.append(f"| **{L['shares_outstanding']}** | {_num(data.shares_outstanding)} |")
        sections.append("")

    # Financial Performance
    if analysis:
        fund = analysis.fundamental
        sections.append(f"## {L['financial_performance']}\n")
        sections.append(f"### {L['profitability']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append("|--------|-------|")
        sections.append(f"| {L['gross_margin']} | {_pct(fund.get('gross_margin'))} |")
        sections.append(f"| {L['operating_margin']} | {_pct(fund.get('operating_margin'))} |")
        sections.append(f"| {L['net_margin']} | {_pct(fund.get('net_margin'))} |")
        sections.append(f"| {L['roe']} | {_pct(fund.get('roe'))} |")
        sections.append(f"| {L['roa']} | {_pct(fund.get('roa'))} |")
        sections.append(f"| {L['roic']} | {_pct(fund.get('roic'))} |")
        sections.append("")

        sections.append(f"### {L['leverage_liquidity']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append("|--------|-------|")
        sections.append(f"| {L['debt_equity']} | {_fmt(fund.get('debt_to_equity'))} |")
        sections.append(f"| {L['net_debt_ebitda']} | {_fmt(fund.get('net_debt_to_ebitda'))} |")
        sections.append(f"| {L['current_ratio']} | {_fmt(fund.get('current_ratio'))} |")
        sections.append("")

        sections.append(f"### {L['cash_flow']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append("|--------|-------|")
        sections.append(f"| {L['operating_cf']} | {_num(fund.get('operating_cf'))} |")
        sections.append(f"| {L['free_cash_flow']} | {_num(fund.get('fcf'))} |")
        sections.append(f"| {L['fcf_revenue']} | {_pct(fund.get('fcf_to_revenue'))} |")
        sections.append("")

        sections.append(f"### {L['per_share']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append("|--------|-------|")
        sections.append(f"| {L['eps']} | {_fmt(fund.get('eps'))} |")
        sections.append(f"| {L['bvps']} | {_fmt(fund.get('bvps'))} |")
        sections.append(f"| {L['dps']} | {_fmt(fund.get('dps'))} |")
        sections.append("")

        sections.append(f"### {L['growth']}\n")
        sections.append(f"| {L['metric']} | {L['value']} |")
        sections.append("|--------|-------|")
        sections.append(f"| {L['revenue_cagr']} | {_pct(fund.get('revenue_cagr'))} |")
        sections.append(f"| {L['earnings_cagr']} | {_pct(fund.get('earnings_cagr'))} |")
        sections.append("")

    # Quarterly Deep-Dive
    if analysis and analysis.quarterly_trends.get("quarters"):
        qt = analysis.quarterly_trends
        sections.append(f"## {L['quarterly_deep_dive']}\n")
        if qt.get("revenue_yoy") is not None:
            sections.append(f"- {L['revenue_yoy']}: {_pct(qt.get('revenue_yoy'))}")
        if qt.get("earnings_yoy") is not None:
            sections.append(f"- {L['earnings_yoy']}: {_pct(qt.get('earnings_yoy'))}")
        if qt.get("revenue_qoq") is not None:
            sections.append(f"- {L['revenue_qoq']}: {_pct(qt.get('revenue_qoq'))}")
        sections.append("")

        quarters = qt["quarters"][:4]
        if quarters:
            sections.append(f"| {L['quarter']} | {L['revenue']} | {L['net_income']} |")
            sections.append("|---------|---------|------------|")
            for q in quarters:
                sections.append(
                    f"| {q['period']} | {_num(q.get('revenue'))} | {_num(q.get('net_income'))} |"
                )
            sections.append("")

    # Sector & Competitive Landscape
    if analysis and analysis.sector_comparison.get("peers"):
        sc = analysis.sector_comparison
        sections.append(f"## {L['sector_landscape']}\n")
        peers = sc["peers"]
        if peers:
            sections.append(f"| {L['company']} | P/E | EV/EBITDA | {L['net_margin']} | {L['roe']} |")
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
        sections.append(f"## {L['macro_context']}\n")
        sections.append(f"| {L['factor']} | {L['assessment']} |")
        sections.append("|--------|-----------|")
        if mi.get("interest_rate_sensitivity"):
            sections.append(f"| {L['interest_rate_sensitivity']} | {mi['interest_rate_sensitivity']} |")
        if mi.get("inflation_exposure"):
            sections.append(f"| {L['inflation_exposure']} | {mi['inflation_exposure']} |")
        if mi.get("economic_cycle"):
            sections.append(f"| {L['economic_cycle']} | {mi['economic_cycle']} |")
        if mi.get("currency_exposure"):
            sections.append(f"| {L['currency']} | {mi['currency_exposure']} |")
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
        sections.append(f"## {L['risk_assessment']}\n")
        if analysis.risks:
            sections.append(f"### {L['risks']}\n")
            for r in analysis.risks:
                sections.append(f"- {r}")
            sections.append("")
        if analysis.strengths:
            sections.append(f"### {L['strengths']}\n")
            for s in analysis.strengths:
                sections.append(f"- {s}")
            sections.append("")

    # Valuation & Target Price
    if valuations:
        sections.append(f"## {L['valuation']}\n")
        sections.append(
            f"| {L['method']} | {L['intrinsic_value']} | {L['current_price']} | "
            f"{L['upside']} | {L['mos_price']} |"
        )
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
                f"| **{L['blended_avg']}** | **{avg:.2f}** | "
                f"{valuations[0].current_price:.2f} | **{avg_up:+.1%}** | - |"
            )
        sections.append("")

        # Sensitivity table for DCF
        dcf_result = next((v for v in valuations if v.method.value == "DCF"), None)
        if dcf_result:
            sections.append(f"### {L['dcf_sensitivity']}\n")
            base_growth = dcf_result.assumptions.growth_rate
            base_discount = dcf_result.assumptions.discount_rate
            growths = [base_growth - 0.02, base_growth - 0.01, base_growth, base_growth + 0.01, base_growth + 0.02]
            discounts = [base_discount - 0.01, base_discount, base_discount + 0.01]

            header = f"| {L['growth_discount']} |"
            for d in discounts:
                header += f" {d:.1%} |"
            sections.append(header)
            sections.append("|" + "---|" * (len(discounts) + 1))

            for g in growths:
                row = f"| {g:.1%} |"
                for d in discounts:
                    base_details = dcf_result.details
                    base_fcf = base_details.get("base_fcf", 0)
                    years = dcf_result.assumptions.projection_years
                    shares = (data.shares_outstanding or 1) if data else 1

                    terminal_g = min(g, dcf_result.assumptions.terminal_growth_rate)
                    if d > terminal_g and base_fcf and shares:
                        pv_sum = 0
                        cf = base_fcf
                        for yr in range(1, years + 1):
                            cf *= (1 + g)
                            pv_sum += cf / (1 + d) ** yr
                        tv = cf * (1 + terminal_g) / (d - terminal_g)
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
        sections.append(f"## {L['bull_bear']}\n")
        sections.append(f"### {L['bull_case']}\n")
        for s in (analysis.strengths or [L["no_bullish"]]):
            sections.append(f"- {s}")
        sections.append("")
        sections.append(f"### {L['bear_case']}\n")
        for r in (analysis.risks or [L["no_bearish"]]):
            sections.append(f"- {r}")
        sections.append("")

    # Appendix
    sections.append(f"## {L['appendix']}\n")
    sections.append(f"### {L['data_sources']}\n")
    if data:
        if data.market.value == "BR":
            sections.append("- Financial Statements: CVM (Comissao de Valores Mobiliarios)")
        else:
            sections.append("- Financial Statements: SEC EDGAR")
        sections.append(f"- {L['market_data_src']}")
        sections.append(f"- {L['macro_data_src']}")
    sections.append("")

    # Disclaimer
    sections.append("---\n")
    sections.append(L["disclaimer"] + "\n")

    return "\n".join(sections)


def save_report(report: StockReport, macro: MacroData | None = None, language: str = "en") -> Path:
    """Save report to file and return the path."""
    content = generate_stock_report(report, macro, language=language)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    filepath = reports_dir / f"{report.ticker}_{timestamp}.md"
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"Report saved to {filepath}")
    return filepath


def generate_portfolio_summary(reports: list[StockReport], language: str = "en") -> str:
    """Generate a portfolio comparison summary."""
    L = _get_labels(language)
    sections = []
    sections.append(f"# {L['portfolio_summary']}\n")
    sections.append(f"*{L['generated']}: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n")

    sections.append(
        f"| {L['ticker']} | {L['company']} | {L['market']} | "
        f"{L['current_price']} | {L['recommendation']} | {L['avg_upside']} |"
    )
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
