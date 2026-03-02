"""AI analyst - generates investment narratives using Claude."""

from __future__ import annotations

from typing import Any

from loguru import logger

from stocksage.config.models import (
    AnalysisResult,
    FinancialData,
    MacroData,
    ValuationResult,
)
from stocksage.config.settings import get_settings

SYSTEM_PROMPT = """You are a senior equity research analyst at a top-tier investment bank. \
You produce institutional-quality investment analysis with clear, data-driven narratives.

Your analysis should:
- Lead with the investment thesis (bull and bear case)
- Reference specific financial metrics and trends
- Contextualize within macroeconomic conditions
- Be balanced and objective
- Use professional financial language
- Include forward-looking considerations with appropriate caveats
- Structure with clear sections: Executive Summary, Key Metrics, Trends, Outlook

CRITICAL DATA INTEGRITY RULES:
- Use ONLY the exact figures explicitly provided in the context below.
- If a metric shows "N/A", do NOT substitute any value from memory or training data — simply omit that metric from your analysis.
- Never invent, estimate, or recall interest rates, GDP figures, inflation, or any financial metrics not present in the context.
- If you are unsure whether a number came from the provided data, do not use it.

Write in a professional, analytical tone. Be concise but thorough."""


def _build_context(
    data: FinancialData,
    analysis: AnalysisResult,
    valuations: list[ValuationResult],
    macro: MacroData,
) -> str:
    """Build structured context for the AI."""
    sections = []

    sections.append(f"# Company: {data.company_name} ({data.ticker})")
    sections.append(f"Market: {data.market.value} | Sector: {data.sector} | Industry: {data.industry}")
    sections.append(f"Current Price: {data.current_price} {data.currency}")
    if data.market_cap:
        sections.append(f"Market Cap: {data.market_cap:,.0f} {data.currency}")

    # Fundamental metrics
    fund = analysis.fundamental
    sections.append("\n## Fundamental Metrics")
    metrics = [
        ("Gross Margin", fund.get("gross_margin"), ".1%"),
        ("Operating Margin", fund.get("operating_margin"), ".1%"),
        ("Net Margin", fund.get("net_margin"), ".1%"),
        ("ROE", fund.get("roe"), ".1%"),
        ("ROA", fund.get("roa"), ".1%"),
        ("ROIC", fund.get("roic"), ".1%"),
        ("D/E", fund.get("debt_to_equity"), ".2f"),
        ("Current Ratio", fund.get("current_ratio"), ".2f"),
        ("EPS", fund.get("eps"), ".2f"),
        ("BVPS", fund.get("bvps"), ".2f"),
        ("Revenue CAGR", fund.get("revenue_cagr"), ".1%"),
        ("Earnings CAGR", fund.get("earnings_cagr"), ".1%"),
    ]
    for name, val, fmt in metrics:
        sections.append(f"- {name}: {val:{fmt}}" if val is not None else f"- {name}: N/A")

    # Quarterly trends
    qt = analysis.quarterly_trends
    if qt.get("revenue_yoy") is not None:
        sections.append(f"\n## Quarterly Trends")
        if qt.get("revenue_yoy") is not None:
            sections.append(f"- Revenue YoY: {qt['revenue_yoy']:.1%}")
        if qt.get("earnings_yoy") is not None:
            sections.append(f"- Earnings YoY: {qt['earnings_yoy']:.1%}")
        if qt.get("revenue_qoq") is not None:
            sections.append(f"- Revenue QoQ: {qt['revenue_qoq']:.1%}")

    # Risks and strengths
    if analysis.risks:
        sections.append("\n## Key Risks")
        for r in analysis.risks:
            sections.append(f"- {r}")
    if analysis.strengths:
        sections.append("\n## Key Strengths")
        for s in analysis.strengths:
            sections.append(f"- {s}")

    # Valuations
    if valuations:
        sections.append("\n## Valuation Results")
        for v in valuations:
            sections.append(
                f"- {v.method.value}: Intrinsic {v.intrinsic_value:.2f} "
                f"(Upside: {v.upside_pct:+.1%})"
            )

    # Macro context
    sections.append("\n## Macro Environment (use ONLY these figures — N/A means data unavailable)")
    macro_items = [
        ("Fed Funds Rate", macro.fed_funds_rate, ".2%"),
        ("Selic Rate", macro.selic_rate, ".2%"),
        ("CPI YoY", macro.cpi_yoy, ".1f"),
        ("GDP Growth", macro.gdp_growth, ".1f"),
        ("Unemployment", macro.unemployment_rate, ".1f"),
        ("Risk-Free Rate", macro.risk_free_rate, ".2%"),
    ]
    for name, val, fmt in macro_items:
        sections.append(f"- {name}: {val:{fmt}}" if val is not None else f"- {name}: N/A")

    return "\n".join(sections)


async def generate_narrative(
    data: FinancialData,
    analysis: AnalysisResult,
    valuations: list[ValuationResult],
    macro: MacroData,
    language: str = "en",
) -> str:
    """Generate AI investment narrative using Claude."""
    settings = get_settings()

    if not settings.anthropic_api_key:
        logger.warning("No Anthropic API key configured, skipping AI narrative")
        return ""

    context = _build_context(data, analysis, valuations, macro)

    lang_instruction = (
        f" Write your entire analysis in {language}." if language.lower() != "en" else ""
    )

    try:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        response = await client.messages.create(
            model=settings.claude_model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Write a comprehensive investment analysis for the following company. "
                        f"Include an executive summary, bull/bear cases, and your overall assessment."
                        f"{lang_instruction}\n\n"
                        f"{context}"
                    ),
                }
            ],
        )
        narrative = response.content[0].text
        logger.info(f"AI narrative generated for {data.ticker}")
        return narrative

    except Exception as e:
        logger.error(f"Failed to generate AI narrative: {e}")
        return ""


def derive_recommendation(valuations: list[ValuationResult]) -> str:
    """Derive recommendation from valuation results."""
    if not valuations:
        return "HOLD"

    avg_upside = sum(v.upside_pct for v in valuations) / len(valuations)

    if avg_upside > 0.15:
        return "BUY"
    elif avg_upside < -0.10:
        return "SELL"
    else:
        return "HOLD"
