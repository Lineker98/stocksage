"""Tests for Pydantic models."""

from __future__ import annotations

import json

import pytest

from stocksage.config.models import (
    AnalysisSettings,
    Market,
    PortfolioConfig,
    StockEntry,
    StockInput,
)


class TestStockEntry:
    def test_basic_creation(self):
        entry = StockEntry(ticker="AAPL", name="Apple")
        assert entry.ticker == "AAPL"
        assert entry.name == "Apple"
        assert entry.cvm_code is None
        assert entry.sec_cik is None
        assert entry.extra_sources == []

    def test_br_stock(self):
        entry = StockEntry(ticker="PETR4", name="Petrobras", cvm_code=9512)
        assert entry.cvm_code == 9512

    def test_us_stock(self):
        entry = StockEntry(ticker="AAPL", name="Apple", sec_cik="0000320193")
        assert entry.sec_cik == "0000320193"


class TestStockInput:
    def test_from_entry_br(self, sample_br_entry):
        stock = StockInput.from_entry(sample_br_entry)
        assert stock.market == Market.BR
        assert stock.ticker == "PETR4"
        assert stock.cvm_code == 9512

    def test_from_entry_us(self, sample_us_entry):
        stock = StockInput.from_entry(sample_us_entry)
        assert stock.market == Market.US
        assert stock.ticker == "AAPL"
        assert stock.sec_cik == "0000320193"

    def test_auto_detect_br(self):
        entry = StockEntry(ticker="VALE3", name="Vale")
        stock = StockInput.from_entry(entry)
        assert stock.market == Market.BR

    def test_auto_detect_us(self):
        entry = StockEntry(ticker="GOOGL", name="Google")
        stock = StockInput.from_entry(entry)
        assert stock.market == Market.US


class TestPortfolioConfig:
    def test_from_json(self):
        raw = {
            "portfolio": [
                {"ticker": "AAPL", "name": "Apple", "sec_cik": "0000320193"},
                {"ticker": "PETR4", "name": "Petrobras", "cvm_code": 9512},
            ]
        }
        config = PortfolioConfig.model_validate(raw)
        assert len(config.portfolio) == 2
        assert config.analysis_settings.quarters_lookback == 8

    def test_with_settings(self):
        raw = {
            "portfolio": [{"ticker": "AAPL", "name": "Apple"}],
            "analysis_settings": {"quarters_lookback": 12, "language": "pt"},
        }
        config = PortfolioConfig.model_validate(raw)
        assert config.analysis_settings.quarters_lookback == 12
        assert config.analysis_settings.language == "pt"

    def test_empty_portfolio_fails(self):
        with pytest.raises(Exception):
            PortfolioConfig.model_validate({"portfolio": "not_a_list"})

    def test_serialization(self, sample_portfolio):
        data = sample_portfolio.model_dump()
        assert len(data["portfolio"]) == 2
        restored = PortfolioConfig.model_validate(data)
        assert restored.portfolio[0].ticker == "PETR4"

    def test_example_json_valid(self):
        from pathlib import Path

        example = Path("config/example_portfolio.json")
        if example.exists():
            raw = json.loads(example.read_text())
            config = PortfolioConfig.model_validate(raw)
            assert len(config.portfolio) > 0


class TestAnalysisSettings:
    def test_defaults(self):
        s = AnalysisSettings()
        assert s.quarters_lookback == 8
        assert s.include_macro is True
        assert s.language == "en"
