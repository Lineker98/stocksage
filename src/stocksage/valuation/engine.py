"""Valuation engine - interactive orchestrator for all valuation methods."""

from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.prompt import Confirm, FloatPrompt, IntPrompt, Prompt
from rich.table import Table

from stocksage.config.models import (
    AnalysisResult,
    FinancialData,
    MacroData,
    ValuationAssumptions,
    ValuationMethod,
    ValuationResult,
)
from stocksage.valuation import custom, dcf, ddm, graham, multiples

console = Console()

METHOD_MODULES = {
    ValuationMethod.DCF: dcf,
    ValuationMethod.DDM: ddm,
    ValuationMethod.MULTIPLES: multiples,
    ValuationMethod.GRAHAM: graham,
    ValuationMethod.CUSTOM: custom,
}


def _check_eligibility(
    data: FinancialData,
    analysis: AnalysisResult,
) -> dict[ValuationMethod, tuple[bool, str]]:
    """Check which valuation methods are eligible."""
    fund = analysis.fundamental
    result = {}

    # DCF: needs FCF and shares
    fcf = fund.get("fcf")
    shares = fund.get("shares_outstanding") or data.shares_outstanding
    if fcf and shares and shares > 0:
        result[ValuationMethod.DCF] = (True, "FCF and shares available")
    else:
        result[ValuationMethod.DCF] = (False, "Requires positive FCF and shares outstanding")

    # DDM: needs dividends
    dps = fund.get("dps")
    if dps and dps > 0:
        result[ValuationMethod.DDM] = (True, "Dividend history available")
    else:
        result[ValuationMethod.DDM] = (False, "Requires dividend history")

    # Multiples: needs EPS or book value
    eps = fund.get("eps")
    bvps = fund.get("bvps")
    if (eps and eps > 0) or (bvps and bvps > 0):
        result[ValuationMethod.MULTIPLES] = (True, "EPS/BVPS available for comparison")
    else:
        result[ValuationMethod.MULTIPLES] = (False, "Requires positive EPS or book value")

    # Graham: needs EPS and BVPS
    if eps and eps > 0 and bvps and bvps > 0:
        result[ValuationMethod.GRAHAM] = (True, "EPS and BVPS available")
    elif eps and eps > 0:
        result[ValuationMethod.GRAHAM] = (True, "EPS available (modified Graham only)")
    else:
        result[ValuationMethod.GRAHAM] = (False, "Requires positive EPS")

    # Custom: always available
    result[ValuationMethod.CUSTOM] = (True, "Custom expression")

    return result


def _get_smart_defaults(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
    method: ValuationMethod,
) -> ValuationAssumptions:
    """Generate smart default assumptions based on analysis."""
    fund = analysis.fundamental

    # Base discount rate from CAPM
    risk_free = macro.risk_free_rate or 0.045
    beta = data.extra_info.get("beta") or 1.0
    erp = macro.equity_risk_premium
    discount_rate = risk_free + beta * erp

    # Growth rate from historical data
    rev_cagr = fund.get("revenue_cagr")
    earn_cagr = fund.get("earnings_cagr")
    growth_rate = 0.05  # default
    if rev_cagr and earn_cagr:
        growth_rate = (rev_cagr + earn_cagr) / 2
    elif rev_cagr:
        growth_rate = rev_cagr
    elif earn_cagr:
        growth_rate = earn_cagr

    # Cap growth rate
    growth_rate = max(min(growth_rate, 0.25), -0.05)

    # Terminal growth
    terminal_growth = min(0.03, growth_rate * 0.5)

    return ValuationAssumptions(
        method=method,
        discount_rate=round(discount_rate, 4),
        growth_rate=round(growth_rate, 4),
        terminal_growth_rate=round(terminal_growth, 4),
        projection_years=5,
        margin_of_safety=0.25,
    )


async def run_interactive_valuation(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
) -> list[ValuationResult]:
    """Run interactive valuation - prompt user for methods and assumptions."""
    eligibility = _check_eligibility(data, analysis)

    # Display available methods
    console.print(f"\n[bold]Valuation Methods for {data.ticker}[/bold]")
    table = Table()
    table.add_column("#", style="cyan")
    table.add_column("Method")
    table.add_column("Status")
    table.add_column("Note")

    methods_list = list(ValuationMethod)
    for i, method in enumerate(methods_list, 1):
        eligible, note = eligibility.get(method, (False, "Unknown"))
        status = "[green]Available[/green]" if eligible else "[red]Unavailable[/red]"
        table.add_row(str(i), method.value, status, note)

    console.print(table)

    # Ask which methods to run
    available_nums = [
        str(i)
        for i, m in enumerate(methods_list, 1)
        if eligibility.get(m, (False, ""))[0]
    ]

    if not available_nums:
        console.print("[yellow]No valuation methods available with current data.[/yellow]")
        return []

    selection = Prompt.ask(
        "Select methods (comma-separated numbers, or 'all' for all available)",
        default="all",
    )

    if selection.strip().lower() == "all":
        selected_methods = [
            m for m in methods_list if eligibility.get(m, (False, ""))[0] and m != ValuationMethod.CUSTOM
        ]
    else:
        try:
            nums = [int(x.strip()) for x in selection.split(",")]
            selected_methods = [methods_list[n - 1] for n in nums if 1 <= n <= len(methods_list)]
        except (ValueError, IndexError):
            console.print("[red]Invalid selection, using all available methods.[/red]")
            selected_methods = [
                m for m in methods_list if eligibility.get(m, (False, ""))[0] and m != ValuationMethod.CUSTOM
            ]

    results: list[ValuationResult] = []

    for method in selected_methods:
        console.print(f"\n[bold cyan]--- {method.value} ---[/bold cyan]")
        defaults = _get_smart_defaults(data, analysis, macro, method)

        # Show defaults and let user override
        console.print(f"  Discount rate: {defaults.discount_rate:.2%}")
        console.print(f"  Growth rate: {defaults.growth_rate:.2%}")
        console.print(f"  Terminal growth: {defaults.terminal_growth_rate:.2%}")
        console.print(f"  Projection years: {defaults.projection_years}")
        console.print(f"  Margin of safety: {defaults.margin_of_safety:.0%}")

        if Confirm.ask("  Use these defaults?", default=True):
            assumptions = defaults
        else:
            assumptions = ValuationAssumptions(
                method=method,
                discount_rate=FloatPrompt.ask(
                    "  Discount rate", default=defaults.discount_rate
                ),
                growth_rate=FloatPrompt.ask(
                    "  Growth rate", default=defaults.growth_rate
                ),
                terminal_growth_rate=FloatPrompt.ask(
                    "  Terminal growth rate", default=defaults.terminal_growth_rate
                ),
                projection_years=IntPrompt.ask(
                    "  Projection years", default=defaults.projection_years
                ),
                margin_of_safety=FloatPrompt.ask(
                    "  Margin of safety", default=defaults.margin_of_safety
                ),
            )

        if method == ValuationMethod.CUSTOM:
            expr = Prompt.ask("  Enter valuation expression")
            assumptions.custom_params["expression"] = expr

        # Run valuation
        module = METHOD_MODULES[method]
        result = await module.run(data, analysis, macro, assumptions)

        if result:
            results.append(result)
            _display_result(result)
        else:
            console.print(f"  [yellow]Could not compute {method.value} valuation.[/yellow]")

    # Comparison table if multiple results
    if len(results) > 1:
        _display_comparison(results)

    return results


async def run_auto_valuation(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
) -> list[ValuationResult]:
    """Run all eligible valuation methods with smart defaults (non-interactive)."""
    eligibility = _check_eligibility(data, analysis)
    results: list[ValuationResult] = []

    for method in ValuationMethod:
        if method == ValuationMethod.CUSTOM:
            continue
        eligible, _ = eligibility.get(method, (False, ""))
        if not eligible:
            continue

        defaults = _get_smart_defaults(data, analysis, macro, method)
        module = METHOD_MODULES[method]
        result = await module.run(data, analysis, macro, defaults)
        if result:
            results.append(result)

    return results


def _display_result(result: ValuationResult) -> None:
    """Display a single valuation result."""
    color = "green" if result.upside_pct > 0 else "red"
    console.print(f"  Intrinsic Value: [bold]{result.intrinsic_value:.2f}[/bold]")
    console.print(f"  Current Price: {result.current_price:.2f}")
    console.print(f"  Upside: [{color}]{result.upside_pct:+.1%}[/{color}]")
    console.print(f"  MoS Price: {result.margin_of_safety_price:.2f}")


def _display_comparison(results: list[ValuationResult]) -> None:
    """Display comparison table for multiple valuation results."""
    console.print("\n[bold]Valuation Comparison[/bold]")
    table = Table()
    table.add_column("Method")
    table.add_column("Intrinsic Value", justify="right")
    table.add_column("Current Price", justify="right")
    table.add_column("Upside", justify="right")
    table.add_column("MoS Price", justify="right")

    for r in results:
        color = "green" if r.upside_pct > 0 else "red"
        table.add_row(
            r.method.value,
            f"{r.intrinsic_value:.2f}",
            f"{r.current_price:.2f}",
            f"[{color}]{r.upside_pct:+.1%}[/{color}]",
            f"{r.margin_of_safety_price:.2f}",
        )

    # Blended average
    avg_value = sum(r.intrinsic_value for r in results) / len(results)
    avg_upside = sum(r.upside_pct for r in results) / len(results)
    table.add_row(
        "[bold]Blended Average[/bold]",
        f"[bold]{avg_value:.2f}[/bold]",
        f"{results[0].current_price:.2f}",
        f"[bold]{avg_upside:+.1%}[/bold]",
        "",
        style="bold",
    )

    console.print(table)
