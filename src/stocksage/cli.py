"""StockSage CLI - main entry point."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from stocksage import __version__

app = typer.Typer(
    name="stocksage",
    help="Professional-grade stock analysis and investment report generator.",
    no_args_is_help=True,
)
console = Console()


def _run_async(coro):
    """Run an async function in the event loop."""
    return asyncio.run(coro)


@app.command()
def analyze(
    config: Path = typer.Option(..., "--config", "-c", help="Path to portfolio JSON config"),
    ticker: Optional[str] = typer.Option(None, "--ticker", "-t", help="Analyze single ticker only"),
    skip_valuation: bool = typer.Option(False, "--skip-valuation", help="Skip interactive valuation"),
    skip_ai: bool = typer.Option(False, "--skip-ai", help="Skip AI narrative generation"),
    years: int = typer.Option(5, "--years", "-y", help="Years of historical data"),
    auto: bool = typer.Option(False, "--auto", help="Non-interactive mode (auto valuation defaults)"),
):
    """Analyze stocks from a portfolio config and generate reports."""
    from stocksage.config.models import PortfolioConfig, StockInput, StockReport
    from stocksage.utils.logging import setup_logging

    setup_logging()

    # Load and validate config
    if not config.exists():
        console.print(f"[red]Config file not found: {config}[/red]")
        raise typer.Exit(1)

    try:
        raw = json.loads(config.read_text())
        portfolio = PortfolioConfig.model_validate(raw)
    except Exception as e:
        console.print(f"[red]Invalid config: {e}[/red]")
        raise typer.Exit(1)

    # Filter to single ticker if specified
    entries = portfolio.portfolio
    if ticker:
        entries = [e for e in entries if e.ticker.upper() == ticker.upper()]
        if not entries:
            console.print(f"[red]Ticker {ticker} not found in config[/red]")
            raise typer.Exit(1)

    stocks = [StockInput.from_entry(e) for e in entries]
    console.print(f"[bold]StockSage v{__version__}[/bold]")
    console.print(f"Analyzing {len(stocks)} stock(s)...\n")

    reports = _run_async(_analyze_stocks(stocks, portfolio, years, skip_valuation, skip_ai, auto))

    if not reports:
        console.print("[yellow]No reports generated.[/yellow]")
        return

    # Save reports
    from stocksage.report.generator import save_report, generate_portfolio_summary

    lang = portfolio.analysis_settings.language
    for report in reports:
        path = save_report(report, language=lang)
        console.print(f"[green]Report saved: {path}[/green]")

    if len(reports) > 1:
        summary = generate_portfolio_summary(reports, language=lang)
        summary_path = Path("reports") / "PORTFOLIO_SUMMARY.md"
        summary_path.write_text(summary, encoding="utf-8")
        console.print(f"[green]Portfolio summary saved: {summary_path}[/green]")


async def _analyze_stocks(stocks, portfolio, years, skip_valuation, skip_ai, auto):
    """Run the full analysis pipeline for all stocks."""
    from stocksage.analysis.fundamental import analyze_fundamental
    from stocksage.analysis.macro_impact import analyze_macro_impact
    from stocksage.analysis.quarterly import analyze_quarterly
    from stocksage.analysis.risks import analyze_risks
    from stocksage.analysis.sector import analyze_sector
    from stocksage.config.models import AnalysisResult, MacroData, StockReport
    from stocksage.data.fetcher import fetch_all, fetch_macro
    from stocksage.valuation.engine import run_auto_valuation, run_interactive_valuation

    reports = []

    for stock in stocks:
        console.print(f"\n[bold cyan]{'='*60}[/bold cyan]")
        console.print(f"[bold cyan]  Analyzing: {stock.name or stock.ticker}[/bold cyan]")
        console.print(f"[bold cyan]{'='*60}[/bold cyan]\n")

        # 1. Fetch data
        with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as progress:
            task = progress.add_task("Fetching financial data...", total=None)
            try:
                data = await fetch_all(stock, years_back=years)
            except Exception as e:
                console.print(f"[red]Failed to fetch data for {stock.ticker}: {e}[/red]")
                continue

            progress.update(task, description="Fetching macro data...")
            try:
                macro = await fetch_macro(stock.market.value)
            except Exception:
                macro = MacroData()

            progress.update(task, completed=True, description="Data fetched!")

        console.print(f"  Statements: {len(data.statements)}")
        console.print(f"  Price history: {len(data.price_history)} days")
        console.print(f"  Current price: {data.current_price}")

        # 2. Analyze
        with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as progress:
            task = progress.add_task("Running fundamental analysis...", total=None)
            fundamental = analyze_fundamental(data)

            progress.update(task, description="Running quarterly analysis...")
            quarterly = analyze_quarterly(data, portfolio.analysis_settings.quarters_lookback)

            progress.update(task, description="Running sector analysis...")
            try:
                sector = await analyze_sector(data)
            except Exception:
                sector = {}

            progress.update(task, description="Analyzing macro impact...")
            macro_impact = analyze_macro_impact(data, fundamental, macro)

            progress.update(task, description="Assessing risks...")
            risks, strengths = analyze_risks(data, fundamental, quarterly)

            progress.update(task, completed=True, description="Analysis complete!")

        analysis = AnalysisResult(
            ticker=data.ticker,
            company_name=data.company_name,
            fundamental=fundamental,
            quarterly_trends=quarterly,
            sector_comparison=sector,
            macro_impact=macro_impact,
            risks=risks,
            strengths=strengths,
        )

        # 3. Valuation
        valuations = []
        if not skip_valuation:
            if auto:
                valuations = await run_auto_valuation(data, analysis, macro)
            else:
                valuations = await run_interactive_valuation(data, analysis, macro)

        # 4. AI Narrative
        ai_narrative = ""
        if not skip_ai:
            with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as progress:
                task = progress.add_task("Generating AI narrative...", total=None)
                from stocksage.ai.analyst import generate_narrative, derive_recommendation

                ai_narrative = await generate_narrative(
                    data, analysis, valuations, macro,
                    language=portfolio.analysis_settings.language,
                )
                progress.update(task, completed=True, description="AI narrative complete!")

        # 5. Build report
        from stocksage.ai.analyst import derive_recommendation

        recommendation = derive_recommendation(valuations)

        report = StockReport(
            ticker=data.ticker,
            market=data.market,
            company_name=data.company_name,
            financial_data=data,
            analysis=analysis,
            valuations=valuations,
            ai_narrative=ai_narrative,
            recommendation=recommendation,
        )
        reports.append(report)

        console.print(f"\n[bold green]Recommendation for {data.ticker}: {recommendation}[/bold green]")

    return reports


@app.command()
def fetch(
    config: Path = typer.Option(..., "--config", "-c", help="Path to portfolio JSON config"),
):
    """Fetch and display raw financial data for stocks in config."""
    from stocksage.config.models import PortfolioConfig, StockInput
    from stocksage.utils.logging import setup_logging

    setup_logging()

    raw = json.loads(config.read_text())
    portfolio = PortfolioConfig.model_validate(raw)
    stocks = [StockInput.from_entry(e) for e in portfolio.portfolio]

    async def _fetch_all():
        from stocksage.data.fetcher import fetch_all

        for stock in stocks:
            console.print(f"\n[bold]{stock.ticker}[/bold]")
            data = await fetch_all(stock)
            console.print(f"  Company: {data.company_name}")
            console.print(f"  Price: {data.current_price}")
            console.print(f"  Market Cap: {data.market_cap}")
            console.print(f"  Statements: {len(data.statements)}")
            console.print(f"  Price history: {len(data.price_history)} days")

    _run_async(_fetch_all())


@app.command()
def cache(
    clear: bool = typer.Option(False, "--clear", help="Clear the cache"),
):
    """Manage the data cache."""
    if clear:
        from stocksage.utils.cache import clear_cache

        clear_cache()
        console.print("[green]Cache cleared.[/green]")
    else:
        from stocksage.config.settings import get_cache_path

        path = get_cache_path()
        console.print(f"Cache directory: {path}")


@app.command()
def info():
    """Show application info and configuration."""
    from stocksage.config.settings import get_settings

    settings = get_settings()
    console.print(f"[bold]StockSage v{__version__}[/bold]\n")
    console.print(f"Claude Model: {settings.claude_model}")
    console.print(f"Cache Dir: {settings.cache_dir}")
    console.print(f"Log Level: {settings.log_level}")
    console.print(f"SEC User-Agent: {settings.sec_user_agent}")
    console.print(f"Anthropic API Key: {'configured' if settings.anthropic_api_key else 'not set'}")
    console.print(f"FRED API Key: {'configured' if settings.fred_api_key else 'not set'}")


if __name__ == "__main__":
    app()
